"""Тесты операций над графом зависимостей."""

from src.graph import (
    build_transitive_graph,
    load_order,
    reverse_edges,
    to_mermaid,
)

GRAPH = {
    "A": ["B", "C"],
    "B": ["D"],
    "C": ["D"],
    "D": [],
}


def getter(graph):
    return lambda pkg: graph.get(pkg, [])


def test_dfs_collects_all_nodes():
    subgraph, has_cycle = build_transitive_graph("A", getter(GRAPH))
    assert set(subgraph) == {"A", "B", "C", "D"}
    assert has_cycle is False


def test_dfs_detects_cycle():
    cyclic = {"A": ["B"], "B": ["A"]}
    _, has_cycle = build_transitive_graph("A", getter(cyclic))
    assert has_cycle is True


def test_dfs_respects_max_depth():
    deep = {"A": ["B"], "B": ["C"], "C": ["D"]}
    subgraph, _ = build_transitive_graph("A", getter(deep), max_depth=1)
    assert set(subgraph) == {"A", "B"}


def test_dfs_without_recursion_on_long_chain():
    chain = {f"N{i:02d}": [f"N{i + 1:02d}"] for i in range(50)}
    chain["N50"] = []
    subgraph, _ = build_transitive_graph("N00", getter(chain))
    assert len(subgraph) == 51


def test_load_order_puts_deps_first():
    order = load_order(GRAPH)
    assert order.index("D") < order.index("B")
    assert order.index("D") < order.index("C")
    assert order.index("B") < order.index("A")
    assert order.index("C") < order.index("A")


def test_load_order_skips_cycle_nodes():
    cyclic = {"A": ["B"], "B": ["A"]}
    order = load_order(cyclic)
    assert order == []


def test_reverse_edges():
    reversed_graph = reverse_edges({"A": ["B"], "B": []})
    assert reversed_graph["B"] == ["A"]
    assert reversed_graph["A"] == []


def test_to_mermaid_format():
    text = to_mermaid({"A": ["B"], "B": []})
    assert text.splitlines()[0] == "flowchart TD"
    assert "    A --> B" in text
