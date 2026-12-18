import networkx as nx
import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from snainsight import Graph
from snainsight.centrality import (
    betweenness_centrality,
    closeness_centrality,
    degree_centrality,
)

# A random undirected graph on 2..25 vertices, as (n, edge list).
graphs = st.integers(min_value=2, max_value=25).flatmap(
    lambda n: st.tuples(
        st.just(n),
        st.lists(st.tuples(st.integers(0, n - 1), st.integers(0, n - 1)), max_size=60),
    )
)


def to_networkx(n: int, edges: list[tuple[int, int]]) -> nx.Graph:
    ref = nx.Graph()
    ref.add_nodes_from(range(n))
    ref.add_edges_from((u, v) for u, v in edges if u != v)
    return ref


def test_path_graph_closeness() -> None:
    # Path 0-1-2: the middle vertex has distances 1,1 (sum 2); the ends have 1,2 (sum 3).
    g = Graph.from_edges(3, [(0, 1), (1, 2)])
    assert np.allclose(closeness_centrality(g), [2 / 3, 1.0, 2 / 3])


def test_isolated_vertex_has_zero_closeness() -> None:
    g = Graph.from_edges(3, [(0, 1)])
    assert closeness_centrality(g)[2] == 0.0


def test_closeness_of_tiny_graphs() -> None:
    assert list(closeness_centrality(Graph.from_edges(0, []))) == []
    assert list(closeness_centrality(Graph.from_edges(1, []))) == [0.0]


def test_closeness_rejects_directed_graphs() -> None:
    g = Graph.from_edges(2, [(0, 1)], directed=True)
    with pytest.raises(ValueError):
        closeness_centrality(g)


def test_degree_centrality_star() -> None:
    g = Graph.from_edges(4, [(0, 1), (0, 2), (0, 3)])
    assert np.allclose(degree_centrality(g), [1.0, 1 / 3, 1 / 3, 1 / 3])


def test_degree_centrality_single_vertex_is_zero() -> None:
    assert list(degree_centrality(Graph.from_edges(1, []))) == [0.0]


@given(graphs)
def test_closeness_matches_networkx(case: tuple[int, list[tuple[int, int]]]) -> None:
    """Property test on random (often disconnected) graphs against the reference."""
    n, edges = case
    g = Graph.from_edges(n, edges)
    expected = nx.closeness_centrality(to_networkx(n, edges))
    assert np.allclose(closeness_centrality(g), [expected[v] for v in range(n)])


@given(graphs)
def test_degree_centrality_matches_networkx(case: tuple[int, list[tuple[int, int]]]) -> None:
    n, edges = case
    g = Graph.from_edges(n, edges)
    expected = nx.degree_centrality(to_networkx(n, edges))
    assert np.allclose(degree_centrality(g), [expected[v] for v in range(n)])


# ---- Brandes betweenness -------------------------------------------------------------------

any_size_graphs = st.integers(min_value=1, max_value=20).flatmap(
    lambda n: st.tuples(
        st.just(n),
        st.lists(st.tuples(st.integers(0, n - 1), st.integers(0, n - 1)), max_size=50),
    )
)


def test_path_graph_betweenness() -> None:
    # Path 0-1-2: only the middle vertex lies on a shortest path between two others.
    g = Graph.from_edges(3, [(0, 1), (1, 2)])
    assert np.allclose(betweenness_centrality(g), [0.0, 1.0, 0.0])
    assert np.allclose(betweenness_centrality(g, normalized=False), [0.0, 1.0, 0.0])


def test_star_graph_betweenness() -> None:
    # The centre of a star with 4 leaves lies on all C(4,2) = 6 leaf-to-leaf shortest paths.
    g = Graph.from_edges(5, [(0, 1), (0, 2), (0, 3), (0, 4)])
    assert np.allclose(betweenness_centrality(g, normalized=False), [6.0, 0, 0, 0, 0])
    assert np.allclose(betweenness_centrality(g), [1.0, 0, 0, 0, 0])


def test_cycle_splits_shortest_paths_evenly() -> None:
    # In the 4-cycle, opposite vertices have two shortest paths, so each middle vertex gets 1/2.
    g = Graph.from_edges(4, [(0, 1), (1, 2), (2, 3), (3, 0)])
    assert np.allclose(betweenness_centrality(g, normalized=False), [0.5, 0.5, 0.5, 0.5])


def test_directed_betweenness_counts_each_direction_once() -> None:
    g = Graph.from_edges(3, [(0, 1), (1, 2)], directed=True)
    assert np.allclose(betweenness_centrality(g, normalized=False), [0.0, 1.0, 0.0])


def test_betweenness_of_tiny_graphs() -> None:
    assert list(betweenness_centrality(Graph.from_edges(0, []))) == []
    assert list(betweenness_centrality(Graph.from_edges(2, [(0, 1)]))) == [0.0, 0.0]


@given(any_size_graphs, st.booleans(), st.booleans())
def test_betweenness_matches_networkx(
    case: tuple[int, list[tuple[int, int]]], directed: bool, normalized: bool
) -> None:
    """Property test: exact agreement with NetworkX on random graphs, both graph kinds."""
    n, edges = case
    g = Graph.from_edges(n, edges, directed=directed)
    ref: nx.Graph = nx.DiGraph() if directed else nx.Graph()
    ref.add_nodes_from(range(n))
    ref.add_edges_from((u, v) for u, v in edges if u != v)
    expected = nx.betweenness_centrality(ref, normalized=normalized)
    ours = betweenness_centrality(g, normalized=normalized)
    assert np.allclose(ours, [expected[v] for v in range(n)])
