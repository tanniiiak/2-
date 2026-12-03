"""Операции над графом: рекурсивный BFS, фильтр, циклы, PlantUML."""


def is_ancestor(
    ancestor: str,
    node: str,
    parents: dict[str, str],
) -> bool:
    """Проверяет, что ancestor - предок node в дереве обхода."""
    current = node
    while current in parents:
        current = parents[current]
        if current == ancestor:
            return True
    return False


def bfs_recursive(
    start: str,
    get_deps: callable,
) -> tuple[dict[str, list[str]], bool]:
    """Обход графа в ширину, реализованный через рекурсию."""
    visited = {start}
    parents: dict[str, str] = {}
    subgraph: dict[str, list[str]] = {}
    state = {"has_cycle": False}

    def step(queue: list[str]) -> None:
        if not queue:
            return
        node = queue[0]
        rest = queue[1:]
        children = list(get_deps(node))
        subgraph[node] = children
        new_nodes = []
        for child in children:
            if child in visited:
                if child == node or is_ancestor(child, node, parents):
                    state["has_cycle"] = True
                continue
            visited.add(child)
            parents[child] = node
            new_nodes.append(child)
        step(rest + new_nodes)

    step([start])
    return subgraph, state["has_cycle"]


def exclude_substring(get_deps: callable, substring: str) -> callable:
    """Исключает из анализа пакеты, имя которых содержит подстроку."""
    if not substring:
        return get_deps

    def get_deps_filtered(pkg: str) -> list[str]:
        return [d for d in get_deps(pkg) if substring not in d]

    return get_deps_filtered


def reverse_edges(graph: dict[str, list[str]]) -> dict[str, list[str]]:
    """Разворачивает рёбра графа для поиска обратных зависимостей."""
    reversed_graph: dict[str, list[str]] = {node: [] for node in graph}
    for node, children in graph.items():
        for child in children:
            reversed_graph.setdefault(child, []).append(node)
    for node in reversed_graph:
        reversed_graph[node].sort()
    return reversed_graph


def to_plantuml(subgraph: dict[str, list[str]]) -> str:
    """Формирует текст диаграммы на языке PlantUML."""
    lines = [
        "@startuml",
        "left to right direction",
        "skinparam componentStyle rectangle",
    ]
    for node in sorted(subgraph):
        for child in sorted(subgraph[node]):
            lines.append(f'"{node}" --> "{child}"')
    lines.append("@enduml")
    return "\n".join(lines) + "\n"
