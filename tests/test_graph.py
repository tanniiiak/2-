"""Тесты операций над графом зависимостей."""

from src.graph import (
    bfs_recursive,
    exclude_substring,
    is_ancestor,
    reverse_edges,
    to_plantuml,
)

GRAPH = {
    "A": ["B", "C"],
    "B": ["D"],
    "C": ["D"],
    "D": [],
}


def getter(graph):
    return lambda pkg: graph.get(pkg, [])


def test_bfs_collects_all_nodes():
    subgraph, has_cycle = bfs_recursive("A", getter(GRAPH))
    assert set(subgraph) == {"A", "B", "C", "D"}
    assert subgraph["A"] == ["B", "C"]
    assert has_cycle is False


def test_bfs_order_is_breadth_first():
    wide = {"A": ["B", "C"], "B": ["D"], "C": ["E"], "D": [], "E": []}
    order = []
    get_deps = getter(wide)
    bfs_recursive("A", lambda pkg: order.append(pkg) or get_deps(pkg))
    assert order.index("B") < order.index("D")
    assert order.index("C") < order.index("D")


def test_bfs_detects_real_cycle():
    cyclic = {"A": ["B"], "B": ["A"]}
    _, has_cycle = bfs_recursive("A", getter(cyclic))
    assert has_cycle is True


def test_bfs_no_false_cycle_on_diamond():
    _, has_cycle = bfs_recursive("A", getter(GRAPH))
    assert has_cycle is False


def test_bfs_recursion_terminates_on_self_loop():
    loop = {"A": ["A"]}
    subgraph, has_cycle = bfs_recursive("A", getter(loop))
    assert subgraph == {"A": ["A"]}
    assert has_cycle is True


def test_is_ancestor():
    parents = {"B": "A", "C": "B"}
    assert is_ancestor("A", "C", parents) is True
    assert is_ancestor("C", "A", parents) is False


def test_exclude_substring_filters_children():
    graph = {"A": ["BC", "BD", "E"]}
    get_deps = exclude_substring(getter(graph), "B")
    assert get_deps("A") == ["E"]
    assert exclude_substring(getter(graph), "")("A") == ["BC", "BD", "E"]


def test_reverse_edges_finds_dependents():
    reversed_graph = reverse_edges({"A": ["B"], "B": ["C"], "C": []})
    assert reversed_graph["C"] == ["B"]
    assert reversed_graph["B"] == ["A"]


def test_reverse_search_via_bfs():
    reversed_graph = reverse_edges(GRAPH)
    subgraph, _ = bfs_recursive("D", getter(reversed_graph))
    assert set(subgraph) == {"D", "B", "C", "A"}


def test_to_plantuml_format():
    text = to_plantuml({"A": ["B"], "B": []})
    assert text.startswith("@startuml")
    assert text.strip().endswith("@enduml")
    assert '"A" --> "B"' in text
