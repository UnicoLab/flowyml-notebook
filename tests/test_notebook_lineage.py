"""Variable rebinding across editing, execution and the public dependency inspector."""

import json

from fastapi.testclient import TestClient

from flowyml_notebook.cell_deps import CellDependencyAnalyzer
from flowyml_notebook.core import Notebook
from flowyml_notebook.ipynb_converter import from_ipynb, to_ipynb
from flowyml_notebook.reactive import CellState, ReactiveGraph, analyze_cell_dependencies
from flowyml_notebook.server import NotebookServer


def test_bindings_follow_document_order_after_edits_moves_and_deletions():
    cells = [("z", "rows = [1]"), ("m", "rows.append(2)"), ("c", "total = sum(rows)")]
    graph = ReactiveGraph.from_cells(cells)
    assert graph.get_execution_order() == ["z", "m", "c"]
    assert graph.get_execution_order(set()) == []
    assert graph.get_upstream("m") == {"z"} and graph.get_upstream("c") == {"m"}
    assert graph.update_cell("z", "rows = [3]") == {"m", "c"}
    assert graph.cells["c"].input_producers == {"rows": "m"}
    assert graph.to_dict()["var_producers"]["rows"] == "m"
    assert graph.reorder(["z", "c", "m"]) == {"c"}
    assert graph.get_execution_order() == ["z", "c", "m"]
    assert graph.get_upstream("c") == {"z"}
    assert graph.reorder(["z", "m", "c"]) == {"c"}
    assert graph.remove_cell("m") == {"c"}
    assert graph.get_upstream("c") == {"z"} and graph.get_cell_state("c") == CellState.STALE
    assert graph.update_cell("z", "other = 3") == {"c"}
    assert not graph.get_upstream("c")


def test_writer_waits_for_readers_of_the_previous_value():
    nb = Notebook()
    for source in [
        "lineage_x = 1",
        "lineage_before = lineage_x + lineage_y",
        "lineage_x = 8",
        "lineage_after = lineage_x",
        "lineage_y = 2",
    ]:
        nb.cell(source)
    assert all(result.success for result in nb.run())
    assert nb.session._namespace["lineage_before"] == 3
    assert nb.session._namespace["lineage_after"] == 8


def test_reactive_rerun_restores_overwritten_inputs_without_running_independent_cells():
    nb = Notebook()
    load = nb.cell("rows = [10]")
    transform = nb.cell("rows += [5]")
    total = nb.cell("answer = sum(rows)")
    independent = nb.cell("unrelated = 42")
    nb.run()
    nb.update_cell(transform.id, "rows += [2]")
    assert [r.cell_id for r in nb.run_stale()] == [load.id, transform.id, total.id]
    assert nb.session._namespace["answer"] == 12
    assert [r.cell_id for r in nb.execute_cell_reactive(total.id)] == [total.id]
    nb.update_cell(load.id, "rows = [20]")
    assert [r.cell_id for r in nb.execute_cell_reactive(total.id)] == [
        load.id,
        transform.id,
        total.id,
    ]
    assert nb.session._namespace["answer"] == 22
    assert independent.execution_count == 1
    nb.reset_kernel()
    assert [r.cell_id for r in nb.execute_cell_reactive(total.id)] == [
        load.id,
        transform.id,
        total.id,
    ]
    assert nb.session._namespace["answer"] == 22


def test_replayed_early_assignment_preserves_later_readers_in_same_batch():
    nb = Notebook()
    start = nb.cell("score = 1")
    early = nb.cell("before = score")
    later = nb.cell("score = 9")
    end = nb.cell("after = score")
    nb.run()
    nb.update_cell(early.id, "before = score + 1")
    nb.update_cell(end.id, "after = score + 1")
    assert [r.cell_id for r in nb.run_stale()] == [c.id for c in (start, early, later, end)]
    assert (nb.session._namespace["before"], nb.session._namespace["after"]) == (2, 10)


def test_function_scope_comprehensions_and_mutation_indexes():
    code = "def score(rows, *, limit=cap):\n    local = [x * weight for x in rows]\n    return local[:limit]"
    assert analyze_cell_dependencies(code) == ({"cap", "weight"}, {"score"})
    assert analyze_cell_dependencies("rows[key] += delta") == ({"rows", "key", "delta"}, {"rows"})
    assert analyze_cell_dependencies("x = 1; y = x") == (set(), {"x", "y"})
    assert analyze_cell_dependencies("rows = []; rows.append(item)") == ({"item"}, {"rows"})
    assert analyze_cell_dependencies("result = [x for x in data if x > threshold]") == (
        {"data", "threshold"},
        {"result"},
    )
    cells = [("load", "values = [1]"), ("edit", "values += [2]"), ("sum", "answer = sum(values)")]
    deps = CellDependencyAnalyzer().build_graph(cells)
    assert deps.edges == [
        {"from_cell": "load", "to_cell": "edit", "via_variable": "values"},
        {"from_cell": "edit", "to_cell": "sum", "via_variable": "values"},
    ]
    assert deps.execution_order == ["load", "edit", "sum"]


def test_api_runs_stale_once_reports_errors_and_rebuilds_an_imported_graph(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    nb = Notebook()
    base = nb.cell("lineage_a = 1")
    other = nb.cell("lineage_b = 2")
    join = nb.cell("lineage_join = lineage_a + lineage_b")
    leaf = nb.cell("lineage_end = lineage_join * 2")
    with TestClient(NotebookServer(nb).app) as client:
        batch = client.post("/api/execute-all").raise_for_status().json()
        assert [(r["cell_id"], r["execution_count"]) for r in batch["results"]] == [
            (c.id, 1) for c in (base, other, join, leaf)
        ]
        for cell, code in [(base, "lineage_a = 3"), (other, "lineage_b = 4")]:
            client.put("/api/cells/" + cell.id, json={"source": code}).raise_for_status()
        batch = client.post("/api/execute-stale").raise_for_status().json()
        assert [r["cell_id"] for r in batch["results"]] == [c.id for c in (base, other, join, leaf)]
        assert all(r["execution_count"] == 2 for r in batch["results"])
        assert nb.session._namespace["lineage_end"] == 14
        assert client.post("/api/execute-stale").json()["results"] == []
        client.put("/api/cells/" + join.id, json={"source": "lineage_join = 1 / (lineage_a - 3)"})
        failed = client.post("/api/cells/" + base.id + "/execute").json()
        assert failed["graph"]["cells"][join.id]["state"] == "error"
        assert failed["graph"]["cells"][leaf.id]["state"] == "stale"
        assert leaf.execution_count == 2

        ids = ["shared-prefix-01", "shared-prefix-02", "x"]
        document = {
            "nbformat": 4,
            "cells": [
                {"id": cid, "cell_type": "code", "source": src}
                for cid, src in zip(ids, ("items = [1]", "items += [2]", "n = len(items)"))
            ],
        }
        converted = to_ipynb(from_ipynb(document))
        assert [c["id"] for c in converted["cells"]] == ids
        response = client.post(
            "/api/import/ipynb", files={"file": ("sample.ipynb", json.dumps(document))}
        )
        response.raise_for_status()
        assert list(client.get("/api/graph").json()["cells"]) == ids
        assert client.get("/api/cells/dependencies").json()["execution_order"] == ids
        assert client.post("/api/execute-all").json()["results"][-1]["success"]
        moved = client.post("/api/cells/x/move?index=1").json()
        assert moved["graph"]["cells"]["x"]["input_producers"] == {"items": ids[0]}
        reset = client.post("/api/kernel/reset").json()["graph"]
        assert reset["cells"]["x"]["input_producers"] == {"items": ids[0]}
        assert all(cell["state"] == "idle" for cell in reset["cells"].values())


def test_opening_a_second_file_drops_previous_graph_nodes(tmp_path):
    one, two = tmp_path / "first.py", tmp_path / "second.py"
    one.write_text("# %% [code] id=first\nold_name = 4\n")
    two.write_text("# %% [code] id=second\nnew_name = 5\n")
    nb = Notebook(file_path=str(one))
    nb.load(str(two))
    assert nb.graph.get_execution_order() == ["second"]
    restored = nb.notebook.to_dict()
    nb.load_from_dict(restored)
    assert nb.cells[0].id == "second" and nb.file_path is None


def test_source_checkout_serves_the_api_before_frontend_assets_are_built(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("flowyml_notebook.server.__file__", str(tmp_path / "server.py"))
    dist = tmp_path / "frontend" / "dist"
    dist.mkdir(parents=True)
    (dist / "index.html").write_text("unbuilt index")
    with TestClient(NotebookServer().app) as client:
        assert client.get("/api/state").raise_for_status().json()["notebook"]["cells"] == []
        assert "/api/state" in client.get("/").raise_for_status().text
