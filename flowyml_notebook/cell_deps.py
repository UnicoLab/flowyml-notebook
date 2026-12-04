"""Smart Cell Dependencies — automatic variable dependency analysis.

Parses Python cells with `ast` to detect which variables each cell defines
and which it consumes, then builds a full dependency graph with topological
ordering and stale-cell propagation.

This powers the "dependency map" view in the FlowyML Notebook GUI, letting
users see at a glance how cells relate and which cells need re-execution
after an upstream edit.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from flowyml_notebook.cells import CellOutput
from flowyml_notebook.reactive import CellDependency as RuntimeCell
from flowyml_notebook.reactive import ReactiveGraph, analyze_cell

# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------


@dataclass
class CellDependency:
    """Analysis result for a single cell."""

    cell_id: str
    defines: list[str] = field(default_factory=list)
    uses: list[str] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)
    functions_defined: list[str] = field(default_factory=list)
    classes_defined: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "cell_id": self.cell_id,
            "defines": self.defines,
            "uses": self.uses,
            "imports": self.imports,
            "functions_defined": self.functions_defined,
            "classes_defined": self.classes_defined,
        }


@dataclass
class DependencyGraph:
    """Full notebook dependency graph."""

    cells: list[CellDependency] = field(default_factory=list)
    edges: list[dict[str, str]] = field(default_factory=list)
    execution_order: list[str] = field(default_factory=list)
    stale_cells: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "cells": [c.to_dict() for c in self.cells],
            "edges": self.edges,
            "execution_order": self.execution_order,
            "stale_cells": self.stale_cells,
        }


# ---------------------------------------------------------------------------
# Public inspection API
# ---------------------------------------------------------------------------


def _describe(cell: RuntimeCell) -> CellDependency:
    return CellDependency(
        cell_id=cell.cell_id,
        defines=sorted(cell.writes),
        uses=sorted(cell.reads),
        imports=cell.imports,
        functions_defined=cell.functions_defined,
        classes_defined=cell.classes_defined,
    )


class CellDependencyAnalyzer:
    """Expose the same variable bindings and execution order used by the notebook kernel."""

    def analyze_cell(self, cell_id: str, source: str) -> CellDependency:
        return _describe(analyze_cell(cell_id, source))

    def build_graph(self, cells: list[tuple[str, str]]) -> DependencyGraph:
        graph = ReactiveGraph.from_cells(cells)
        nodes = graph.cells.values()
        return DependencyGraph(
            cells=[_describe(node) for node in nodes],
            edges=[
                {"from_cell": parent, "to_cell": node.cell_id, "via_variable": variable}
                for node in nodes
                for variable, parent in sorted(node.input_producers.items())
            ],
            execution_order=graph.get_execution_order(),
        )

    def get_execution_order(self, cells: list[tuple[str, str]]) -> list[str]:
        return ReactiveGraph.from_cells(cells).get_execution_order()

    def find_stale_cells(self, modified_cell_id: str, cells: list[tuple[str, str]]) -> list[str]:
        graph = ReactiveGraph.from_cells(cells)
        return graph.get_execution_order(graph.mark_downstream_stale(modified_cell_id))

    suggest_cell_order = get_execution_order


# ---------------------------------------------------------------------------
# Rich output formatter
# ---------------------------------------------------------------------------


def format_dependency_output(graph: DependencyGraph) -> CellOutput:
    """Render a text-based dependency tree as rich HTML."""
    lines: list[str] = []

    # Header
    lines.append("╔══════════════════════════════════════╗")
    lines.append("║     📊 Cell Dependency Graph         ║")
    lines.append("╚══════════════════════════════════════╝")
    lines.append("")

    # Per-cell summary
    for dep in graph.cells:
        label = f"[{dep.cell_id}]"
        lines.append(f"┌─ {label}")
        if dep.defines:
            lines.append(f"│  defines : {', '.join(dep.defines)}")
        if dep.uses:
            lines.append(f"│  uses    : {', '.join(dep.uses)}")
        if dep.imports:
            lines.append(f"│  imports : {', '.join(dep.imports)}")
        if dep.functions_defined:
            lines.append(f"│  funcs   : {', '.join(dep.functions_defined)}")
        if dep.classes_defined:
            lines.append(f"│  classes : {', '.join(dep.classes_defined)}")
        lines.append("└──────────")

    # Edges
    if graph.edges:
        lines.append("")
        lines.append("Edges:")
        for edge in graph.edges:
            lines.append(f"  {edge['from_cell']} ──({edge['via_variable']})──▶ {edge['to_cell']}")

    # Execution order
    lines.append("")
    lines.append(f"Execution order: {' → '.join(graph.execution_order)}")

    # Stale cells
    if graph.stale_cells:
        lines.append(f"⚠ Stale cells: {', '.join(graph.stale_cells)}")

    text = "\n".join(lines)

    html = (
        "<div style=\"font-family:'JetBrains Mono',monospace;font-size:0.78rem;"
        "padding:14px;background:#0f172a;border-radius:8px;"
        "border:1px solid rgba(255,255,255,0.06);white-space:pre;overflow-x:auto;"
        f'color:#e2e8f0">{_html_escape(text)}</div>'
    )

    return CellOutput(
        output_type="html",
        data=html,
        metadata={"dependency_graph": graph.to_dict()},
    )


def _html_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    )
