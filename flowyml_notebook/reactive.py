"""Reactive dependency graph for notebook cells.

Analyzes Python AST to determine which variables each cell reads/writes,
builds a dependency DAG, and computes topological execution order.
When a cell is modified, identifies all downstream cells that need re-execution.
"""

import ast
import builtins
import heapq
import logging
import symtable
from collections import defaultdict, deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable

logger = logging.getLogger(__name__)


class CellState(str, Enum):
    """Execution state of a cell."""

    IDLE = "idle"
    QUEUED = "queued"
    RUNNING = "running"
    SUCCESS = "success"
    ERROR = "error"
    STALE = "stale"  # Upstream changed, needs re-run


@dataclass
class CellDependency:
    """Dependency information for a single cell."""

    cell_id: str
    reads: set[str] = field(default_factory=set)  # Variables this cell reads
    writes: set[str] = field(default_factory=set)  # Variables this cell defines
    upstream: set[str] = field(default_factory=set)  # Cell IDs this depends on
    downstream: set[str] = field(default_factory=set)  # Cell IDs that depend on this
    state: CellState = CellState.IDLE
    input_producers: dict[str, str] = field(default_factory=dict)
    imports: list[str] = field(default_factory=list)
    functions_defined: list[str] = field(default_factory=list)
    classes_defined: list[str] = field(default_factory=list)


# Common operations that write back into the object held in the notebook namespace.
_MUTATORS = {
    "append",
    "extend",
    "insert",
    "pop",
    "remove",
    "update",
    "clear",
    "sort",
    "reverse",
    "add",
    "discard",
    "fill",
    "resize",
    "put",
    "itemset",
}
_INPLACE_METHODS = {
    "drop",
    "fillna",
    "sort_values",
    "sort_index",
    "rename",
    "reset_index",
    "set_index",
    "replace",
    "clip",
    "interpolate",
    "dropna",
    "eval",
    "query",
}
_BUILTINS = set(dir(builtins)) | {"__name__", "__file__", "__doc__"}


class _NameExtractor(ast.NodeVisitor):
    """Collect module bindings in evaluation order. Inner scopes keep their local names."""

    def __init__(self, dep: CellDependency):
        self.dep = dep
        self.local_names: set[str] = set()
        self.has_nested_scopes = False

    def read(self, name):
        if name not in self.dep.writes and name not in self.local_names:
            self.dep.reads.add(name)

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            self.read(node.id)
        elif node.id not in self.local_names:
            self.dep.writes.add(node.id)

    def visit_Import(self, node):
        for alias in node.names:
            self.dep.writes.add(alias.asname or alias.name.split(".")[0])
            self.dep.imports.append(alias.name)

    def visit_ImportFrom(self, node):
        for alias in node.names:
            self.dep.imports.append(
                "." * node.level + (node.module + "." if node.module else "") + alias.name
            )
            if alias.name != "*" and node.module != "__future__":
                self.dep.writes.add(alias.asname or alias.name)

    def visit_FunctionDef(self, node):
        self.has_nested_scopes = True
        for expression in node.decorator_list:
            self.visit(expression)
        self.visit(node.args)
        if node.returns:
            self.visit(node.returns)
        self.dep.functions_defined.append(node.name)
        self.dep.writes.add(node.name)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Lambda(self, node):
        self.has_nested_scopes = True
        self.visit(node.args)

    def visit_ClassDef(self, node):
        self.has_nested_scopes = True
        for expression in [*node.decorator_list, *node.bases, *node.keywords]:
            self.visit(expression)
        self.dep.classes_defined.append(node.name)
        self.dep.writes.add(node.name)

    def visit_ListComp(self, node):
        previous = self.local_names.copy()
        for generator in node.generators:
            self.visit(generator.iter)
            self.local_names.update(
                n.id for n in ast.walk(generator.target) if isinstance(n, ast.Name)
            )
            for condition in generator.ifs:
                self.visit(condition)
        if isinstance(node, ast.DictComp):
            self.visit(node.key)
            self.visit(node.value)
        else:
            self.visit(node.elt)
        self.local_names = previous

    visit_SetComp = visit_DictComp = visit_GeneratorExp = visit_ListComp

    @staticmethod
    def base_name(target):
        while isinstance(target, (ast.Attribute, ast.Subscript)):
            target = target.value
        return target.id if isinstance(target, ast.Name) else None

    def store(self, target):
        if isinstance(target, (ast.Tuple, ast.List)):
            for child in target.elts:
                self.store(child)
        elif isinstance(target, ast.Starred):
            self.store(target.value)
        else:
            self.visit(target)  # Includes the index and base of a subscript store.
            name = self.base_name(target)
            if name is not None and name not in self.local_names:
                self.dep.writes.add(name)

    def visit_Assign(self, node):
        self.visit(node.value)
        for target in node.targets:
            self.store(target)

    def visit_NamedExpr(self, node):
        self.visit(node.value)
        self.store(node.target)

    def visit_AnnAssign(self, node):
        if node.value is not None:
            self.visit(node.value)
            self.store(node.target)
        self.visit(node.annotation)

    def visit_AugAssign(self, node):
        name = self.base_name(node.target)
        if name is not None:
            self.read(name)
        self.visit(node.value)
        self.store(node.target)

    def visit_Delete(self, node):
        for target in node.targets:
            name = self.base_name(target)
            if name is not None:
                self.read(name)
            self.store(target)

    def visit_Call(self, node):
        self.generic_visit(node)
        if isinstance(node.func, ast.Attribute):
            method = node.func.attr
            inplace = any(
                kw.arg == "inplace"
                and isinstance(kw.value, ast.Constant)
                and kw.value.value is True
                for kw in node.keywords
            )
            if method in _MUTATORS or (inplace and method in _INPLACE_METHODS):
                name = self.base_name(node.func.value)
                if name is not None and name not in self.local_names:
                    self.dep.writes.add(name)

    def visit_For(self, node):
        self.visit(node.iter)
        self.store(node.target)
        for child in node.body + node.orelse:
            self.visit(child)

    visit_AsyncFor = visit_For

    def visit_ExceptHandler(self, node):
        if node.type:
            self.visit(node.type)
        if node.name:
            self.dep.writes.add(node.name)
        for child in node.body:
            self.visit(child)


def analyze_cell(cell_id: str, source: str) -> CellDependency:
    """Identify notebook variables and declarations without executing the cell."""
    dep = CellDependency(cell_id)
    try:
        tree = ast.parse(source)
        visitor = _NameExtractor(dep)
        visitor.visit(tree)
        if visitor.has_nested_scopes:
            # The compiler distinguishes globals used by functions/methods from parameters,
            # local assignments, and closure variables. Only globals link notebook cells.
            scopes = list(symtable.symtable(source, "<cell>", "exec").get_children())
            while scopes:
                scope = scopes.pop()
                for symbol in scope.get_symbols():
                    if symbol.is_global() and symbol.is_referenced():
                        visitor.read(symbol.get_name())
                scopes.extend(scope.get_children())
    except (SyntaxError, ValueError):
        return CellDependency(cell_id)
    dep.reads -= _BUILTINS
    return dep


def analyze_cell_dependencies(source: str) -> tuple[set[str], set[str]]:
    """Return external variable reads and module-level writes in a Python cell."""
    dep = analyze_cell("", source)
    return dep.reads, dep.writes


class ReactiveGraph:
    """Reactive dependency graph for notebook cells.

    Maintains a DAG of cell dependencies based on variable reads/writes.
    When a cell changes, computes which downstream cells become stale
    and the correct execution order.
    """

    def __init__(self):
        self._cells: dict[str, CellDependency] = {}
        self._var_producers: dict[str, str] = {}
        self._before_overwrite: dict[str, set[str]] = {}

    @classmethod
    def from_cells(cls, cells: Iterable[tuple[str, str]]) -> "ReactiveGraph":
        """Build the graph once from cells in document order."""
        graph = cls()
        graph._cells = {cid: analyze_cell(cid, source) for cid, source in cells}
        graph._rebuild_edges()
        return graph

    @property
    def cells(self) -> dict[str, CellDependency]:
        return dict(self._cells)

    def update_cell(self, cell_id: str, source: str) -> set[str]:
        """Invalidate consumers of both removed and newly supplied variables."""
        previous = self._find_downstream(cell_id)
        edited = analyze_cell(cell_id, source)
        if cell_id in self._cells:
            edited.state = CellState.STALE
        self._cells[cell_id] = edited
        self._rebuild_edges()
        return self._mark_stale(previous | self._find_downstream(cell_id))

    def remove_cell(self, cell_id: str) -> set[str]:
        if cell_id not in self._cells:
            return set()
        stale = self._find_downstream(cell_id)
        del self._cells[cell_id]
        self._rebuild_edges()
        return self._mark_stale(stale)

    def reorder(self, cell_ids: Iterable[str]) -> set[str]:
        """Rebind reads when cells move. Keep execution state for unaffected cells."""
        old = {cid: dep.input_producers for cid, dep in self._cells.items()}
        self._cells = {cid: self._cells[cid] for cid in cell_ids if cid in self._cells}
        self._rebuild_edges()
        changed = {cid for cid, dep in self._cells.items() if old[cid] != dep.input_producers}
        stale = set(changed)
        for cid in changed:
            stale.update(self._find_downstream(cid))
        return self._mark_stale(stale)

    def mark_downstream_stale(self, cell_id: str) -> set[str]:
        return self._mark_stale(self._find_downstream(cell_id))

    def _mark_stale(self, cells: set[str]) -> set[str]:
        for cid in cells:
            self._cells[cid].state = CellState.STALE
        return cells

    def get_execution_order(self, cell_ids: set[str] | None = None) -> list[str]:
        """Order dependencies first, using document order to break ties."""
        targets = [cid for cid in self._cells if cell_ids is None or cid in cell_ids]
        position = {cid: index for index, cid in enumerate(targets)}
        children: dict[str, list[str]] = defaultdict(list)
        counts = {}
        for cid in targets:
            parents = (
                self._cells[cid].upstream | self._before_overwrite.get(cid, set())
            ) & position.keys()
            counts[cid] = len(parents)
            for parent in parents:
                children[parent].append(cid)
        ready = [index for index, cid in enumerate(targets) if counts[cid] == 0]
        heapq.heapify(ready)
        ordered = []
        while ready:
            cid = targets[heapq.heappop(ready)]
            ordered.append(cid)
            for child in children[cid]:
                counts[child] -= 1
                if counts[child] == 0:
                    heapq.heappush(ready, position[child])
        if len(ordered) < len(targets):
            remaining = [cid for cid in targets if counts[cid]]
            logger.warning("Circular dependency involving cells: %s", remaining)
            ordered.extend(remaining)
        return ordered

    def get_stale_cells(self) -> set[str]:
        """Get all cells currently marked as stale."""
        return {cid for cid, dep in self._cells.items() if dep.state == CellState.STALE}

    def get_reactive_order(self, targets: set[str], live_writers: dict[str, str]) -> list[str]:
        """Include producers whose value is missing or has since been overwritten in the kernel."""
        if not targets:
            return []
        order = self.get_execution_order()
        required = set(targets)
        while True:
            # Pull in missing inputs transitively, even on a freshly started kernel.
            for cid in reversed(order):
                if cid in required:
                    required.update(
                        source
                        for name, source in self._cells[cid].input_producers.items()
                        if live_writers.get(name) != source
                        or self._cells[source].state == CellState.STALE
                    )

            # Replaying an earlier assignment can itself overwrite an otherwise available input.
            live = live_writers.copy()
            missing = set()
            for cid in order:
                if cid in required:
                    dep = self._cells[cid]
                    missing.update(
                        source
                        for name, source in dep.input_producers.items()
                        if live.get(name) != source
                    )
                    live.update(dict.fromkeys(dep.writes, cid))
            if missing <= required:
                return [cid for cid in order if cid in required]
            required.update(missing)

    def get_writes(self, cell_id: str) -> set[str]:
        dep = self._cells.get(cell_id)
        return set(dep.writes) if dep else set()

    def get_cell_state(self, cell_id: str) -> CellState:
        """Get the current state of a cell."""
        if cell_id in self._cells:
            return self._cells[cell_id].state
        return CellState.IDLE

    def set_cell_state(self, cell_id: str, state: CellState) -> None:
        """Set the state of a cell."""
        if cell_id in self._cells:
            self._cells[cell_id].state = state

    def get_upstream(self, cell_id: str) -> set[str]:
        """Get cell IDs that this cell depends on."""
        if cell_id in self._cells:
            return set(self._cells[cell_id].upstream)
        return set()

    def get_downstream(self, cell_id: str) -> set[str]:
        """Get cell IDs that depend on this cell."""
        if cell_id in self._cells:
            return set(self._cells[cell_id].downstream)
        return set()

    def _rebuild_edges(self) -> None:
        """Bind each read to the preceding writer, or a later initializer for forward references."""
        writers: dict[str, list[str]] = defaultdict(list)
        initial: dict[str, str] = {}
        for cid, dep in self._cells.items():
            dep.upstream.clear()
            dep.downstream.clear()
            dep.input_producers = {}
            for name in dep.writes:
                writers[name].append(cid)
                if name not in dep.reads:
                    initial.setdefault(name, cid)

        latest: dict[str, str] = {}
        consumers: dict[tuple[str, str], set[str]] = defaultdict(set)
        for cid, dep in self._cells.items():
            for name in dep.reads:
                source = latest.get(name, initial.get(name))
                if source is not None and source != cid:
                    dep.input_producers[name] = source
                    dep.upstream.add(source)
                    self._cells[source].downstream.add(cid)
                    consumers[name, source].add(cid)
            latest.update(dict.fromkeys(dep.writes, cid))
        self._var_producers = latest

        # Cells share a live Python namespace. Finish reading a value before the next
        # writer can replace it, even when a reader waits for a forward dependency.
        self._before_overwrite = defaultdict(set)
        for name, versions in writers.items():
            if name in initial and versions[0] != initial[name]:
                versions.remove(initial[name])
                versions.insert(0, initial[name])
            for old, new in zip(versions, versions[1:]):
                self._before_overwrite[new].add(old)
                self._before_overwrite[new].update(consumers.get((name, old), set()) - {new})

    def _find_downstream(self, cell_id: str) -> set[str]:
        if cell_id not in self._cells:
            return set()
        visited = {cell_id}
        queue = deque([cell_id])
        while queue:
            for child in self._cells[queue.popleft()].downstream - visited:
                visited.add(child)
                queue.append(child)
        return visited - {cell_id}

    def to_dict(self) -> dict:
        """Serialize the graph for API/WebSocket transmission."""
        return {
            "cells": {
                cid: {
                    "reads": sorted(dep.reads),
                    "writes": sorted(dep.writes),
                    "upstream": sorted(dep.upstream),
                    "input_producers": dict(sorted(dep.input_producers.items())),
                    "downstream": sorted(dep.downstream),
                    "state": dep.state.value,
                }
                for cid, dep in self._cells.items()
            },
            "var_producers": dict(self._var_producers),
        }
