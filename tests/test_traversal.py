import networkx as nx
import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from snainsight import Graph
from snainsight.traversal import bfs_distances


def test_path_graph_distances() -> None:
    g = Graph.from_edges(4, [(0, 1), (1, 2), (2, 3)])
    assert list(bfs_distances(g, 0)) == [0, 1, 2, 3]


def test_unreachable_vertices_are_minus_one() -> None:
    g = Graph.from_edges(4, [(0, 1)])
    assert list(bfs_distances(g, 0)) == [0, 1, -1, -1]


def test_directed_edges_are_respected() -> None:
    g = Graph.from_edges(3, [(0, 1), (1, 2)], directed=True)
    assert list(bfs_distances(g, 2)) == [-1, -1, 0]


def test_source_out_of_range_is_rejected() -> None:
    g = Graph.from_edges(3, [(0, 1)])
    with pytest.raises(ValueError):
        bfs_distances(g, 3)


@given(
    st.integers(min_value=1, max_value=30).flatmap(
        lambda n: st.tuples(
            st.just(n),
            st.lists(st.tuples(st.integers(0, n - 1), st.integers(0, n - 1)), max_size=80),
            st.integers(0, n - 1),
        )
    )
)
def test_bfs_matches_networkx(case: tuple[int, list[tuple[int, int]], int]) -> None:
    """Property test: distances equal the reference implementation's on random graphs."""
    n, edges, source = case
    g = Graph.from_edges(n, edges)
    ref = nx.Graph()
    ref.add_nodes_from(range(n))
    ref.add_edges_from((u, v) for u, v in edges if u != v)
    lengths = nx.single_source_shortest_path_length(ref, source)
    expected = np.array([lengths.get(v, -1) for v in range(n)])
    assert np.array_equal(bfs_distances(g, source), expected)