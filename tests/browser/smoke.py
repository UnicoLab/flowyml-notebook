"""Exercise the built Notebook UI with external connections blocked."""

import os
import socket
from threading import Thread
from urllib.parse import urlsplit

import uvicorn
from playwright.sync_api import expect, sync_playwright

from flowyml_notebook.core import Notebook
from flowyml_notebook.server import NotebookServer


def test_offline_edit_run_and_inspect(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("FMLN_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setenv("IPYTHONDIR", str(tmp_path / "ipython"))
    notebook = Notebook()
    notebook.load_from_dict(
        {
            "metadata": {"name": "Weekly totals"},
            "cells": [
                {"id": "source", "source": "values = [1]"},
                {"id": "transform", "source": "values += [2]"},
                {"id": "count", "source": "print(sum(values))"},
                {"id": "sql", "cell_type": "sql", "source": "SELECT 7 AS sample"},
            ],
        }
    )
    server = uvicorn.Server(uvicorn.Config(NotebookServer(notebook).app, log_level="warning"))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        sock.listen()
        origin = f"http://127.0.0.1:{sock.getsockname()[1]}"
        worker = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        worker.start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
                page = browser.new_page(viewport={"width": 1600, "height": 950})
                page.route(
                    "**/*",
                    lambda route: (
                        route.continue_()
                        if route.request.url.startswith(origin + "/")
                        else route.abort()
                    ),
                )
                errors = []
                posts = []
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                page.on(
                    "request",
                    lambda req: (
                        posts.append(urlsplit(req.url).path) if req.method == "POST" else None
                    ),
                )
                page.goto(origin)
                editors = page.locator(".monaco-editor")
                expect(editors).to_have_count(4)

                def edit(index, code):
                    editors.nth(index).locator(".view-lines").click()
                    page.keyboard.press("ControlOrMeta+a")
                    page.keyboard.insert_text(code)

                edit(0, "values = [10]")
                edit(1, "values += [5]")
                with page.expect_response(
                    lambda res: res.url == origin + "/api/execute-all"
                ) as run:
                    page.get_by_role("button", name="Run All", exact=True).click()
                batch = run.value.json()
                assert [
                    (r["cell_id"], r["execution_count"], r["success"]) for r in batch["results"]
                ] == [
                    ("source", 1, True),
                    ("transform", 1, True),
                    ("count", 1, True),
                    ("sql", 1, True),
                ]
                count_cell = page.locator(".cell").nth(2)
                expect(count_cell.get_by_text("15", exact=True)).to_be_visible()
                assert [path for path in posts if "execute" in path] == ["/api/execute-all"]
                edit(1, "values += [2]")
                with page.expect_response(
                    lambda res: res.url == origin + "/api/execute-stale"
                ) as rerun:
                    page.get_by_role("button", name="Run 2 Stale", exact=True).click()
                assert [r["cell_id"] for r in rerun.value.json()["results"]] == [
                    "source",
                    "transform",
                    "count",
                ]
                expect(count_cell.get_by_text("12", exact=True)).to_be_visible()
                page.get_by_title("Pipeline DAG (⌘ ⇧ D)").click()
                edges = page.locator(".react-flow__edge")
                expect(edges).to_have_count(2)
                for edge in ("var-source-transform-values", "var-transform-count-values"):
                    expect(page.get_by_test_id("rf__edge-" + edge)).to_be_visible()
                assert errors == []
                browser.close()
        finally:
            server.should_exit = True
            worker.join(timeout=10)
