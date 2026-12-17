import networkx as nx
import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from snainsight import Graph


def test_small_undirected_graph() -> None:
    g = Graph.from_edges(4, [(0, 1), (1, 2), (2, 0), (2, 3)])
    assert g.n == 4
    assert g.m == 4
    assert list(g.neighbors(2)) == [0, 1, 3]
    assert list(g.degree()) == [2, 2, 3, 1]


def test_self_loops_and_duplicates_removed() -> None:
    g = Graph.from_edges(3, [(0, 0), (0, 1), (1, 0), (0, 1)])
    assert g.m == 1


def test_directed_graph_keeps_direction() -> None:
    g = Graph.from_edges(3, [(0, 1), (1, 2)], directed=True)
    assert g.m == 2
    assert list(g.neighbors(1)) == [2]
    assert list(g.neighbors(2)) == []


def test_edge_out_of_range_is_rejected() -> None:
    with pytest.raises(ValueError):
        Graph.from_edges(2, [(0, 5)])


def test_negative_n_is_rejected() -> None:
    with pytest.raises(ValueError):
        Graph.from_edges(-1, [])


@given(
    st.integers(min_value=1, max_value=30).flatmap(
        lambda n: st.tuples(
            st.just(n),
            st.lists(
                st.tuples(st.integers(0, n - 1), st.integers(0, n - 1)), max_size=80
            ),
        )
    )
)
def test_degree_matches_networkx(case: tuple[int, list[tuple[int, int]]]) -> None:
    """Property test: our CSR degrees equal the reference implementation's degrees."""
    n, edges = case
    g = Graph.from_edges(n, edges)
    ref = nx.Graph()
    ref.add_nodes_from(range(n))
    ref.add_edges_from((u, v) for u, v in edges if u != v)
    expected = np.array([ref.degree(v) for v in range(n)])
    assert np.array_equal(g.degree(), expected)
    assert g.m == ref.number_of_edges()
