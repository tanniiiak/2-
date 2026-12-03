"""Операции над графом зависимостей: DFS, циклы, порядок загрузки, Mermaid."""

from collections import deque
from typing import Callable


def build_transitive_graph(
    start: str,
    get_deps: Callable[[str], list[str]],
    max_depth: int = -1,
) -> tuple[dict[str, list[str]], bool]:
    """Строит транзитивный граф итеративным DFS без рекурсии."""
    visited: set[str] = set()
    on_path: set[str] = set()
    subgraph: dict[str, list[str]] = {}
    has_cycle = False
    stack: list[tuple[str, int, bool]] = [(start, 0, False)]

    while stack:
        node, depth, leaving = stack.pop()
        if leaving:
            on_path.discard(node)
            continue
        if node in visited:
            if node in on_path:
                has_cycle = True
            continue
        visited.add(node)
        on_path.add(node)
        children = list(get_deps(node))
        subgraph[node] = children
        stack.append((node, depth, True))
        if max_depth == -1 or depth < max_depth:
            for child in reversed(children):
                if child in visited:
                    if child in on_path:
                        has_cycle = True
                else:
                    stack.append((child, depth + 1, False))

    return subgraph, has_cycle


def reverse_edges(graph: dict[str, list[str]]) -> dict[str, list[str]]:
    """Разворачивает рёбра графа."""
    reversed_graph: dict[str, list[str]] = {node: [] for node in graph}
    for node, children in graph.items():
        for child in children:
            reversed_graph.setdefault(child, []).append(node)
    for node in reversed_graph:
        reversed_graph[node].sort()
    return reversed_graph


def load_order(subgraph: dict[str, list[str]]) -> list[str]:
    """Топологический порядок: зависимости идут раньше зависимых."""
    inside = set(subgraph)
    dep_count = {
        node: sum(1 for child in children if child in inside)
        for node, children in subgraph.items()
    }
    dependents: dict[str, list[str]] = {node: [] for node in subgraph}
    for node, children in subgraph.items():
        for child in children:
            if child in inside:
                dependents[child].append(node)
    for node in dependents:
        dependents[node].sort()

    queue = deque(
        sorted(node for node, count in dep_count.items() if count == 0)
    )
    order = []
    while queue:
        node = queue.popleft()
        order.append(node)
        for parent in dependents[node]:
            dep_count[parent] -= 1
            if dep_count[parent] == 0:
                queue.append(parent)
    return order


def to_mermaid(subgraph: dict[str, list[str]]) -> str:
    """Формирует текст диаграммы на языке Mermaid."""
    lines = ["flowchart TD"]
    for node in sorted(subgraph):
        for child in sorted(subgraph[node]):
            lines.append(f"    {node} --> {child}")
    return "\n".join(lines) + "\n"
