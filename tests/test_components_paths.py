"""Đối chứng NetworkX (N1) và kiểm thử thuộc tính cho các bất biến của T5."""

import networkx as nx
import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from snainsight.components import bridges_and_articulation_points, strongly_connected_components
from snainsight.paths import dijkstra, shortest_path, walk_counts
from snainsight.weighted import WeightedGraph as Graph
from strategies import graphs, to_nx


@given(graphs(directed=True))
def test_scc_matches_networkx(g):
    ours = {frozenset(c) for c in strongly_connected_components(g)}
    assert ours == {frozenset(c) for c in nx.strongly_connected_components(to_nx(g))}


@given(graphs(directed=True))
def test_scc_is_reverse_topological(g):
    order = {v: i for i, c in enumerate(strongly_connected_components(g)) for v in c}
    assert all(order[u] >= order[v] for u, v, _ in g.edges())


@given(graphs())
def test_bridges_and_cut_vertices_match_networkx(g):
    h = to_nx(g)
    h.remove_edges_from(list(nx.selfloop_edges(h)))
    bridges, cut = bridges_and_articulation_points(g)
    assert set(bridges) == {(min(e), max(e)) for e in nx.bridges(h)}
    assert set(cut) == set(nx.articulation_points(h))


@given(graphs(directed=True))
def test_cut_structure_of_directed_graph_uses_underlying_graph(g):
    h = to_nx(g).to_undirected()
    h.remove_edges_from(list(nx.selfloop_edges(h)))
    assert set(bridges_and_articulation_points(g)[1]) == set(nx.articulation_points(h))


def test_deep_path_does_not_overflow():
    n = 50_000
    g = Graph.from_edges(n, ((i, i + 1) for i in range(n - 1)))
    bridges, cut = bridges_and_articulation_points(g)
    assert len(bridges) == n - 1 and len(cut) == n - 2
    assert len(strongly_connected_components(g)) == 1


@given(graphs(directed=True), st.data())
def test_bfs_shortest_path(g, data):
    s = data.draw(st.integers(0, g.n - 1))
    t = data.draw(st.integers(0, g.n - 1))
    path = shortest_path(g, s, t)
    h = to_nx(g)
    if path is None:
        assert not nx.has_path(h, s, t)
    else:
        assert path[0] == s and path[-1] == t and nx.is_path(h, path)
        assert len(path) - 1 == nx.shortest_path_length(h, s, t)


@given(st.data())
def test_dijkstra(data):
    n = data.draw(st.integers(1, 10))
    v = st.integers(0, n - 1)
    edges = data.draw(st.lists(st.tuples(v, v, st.integers(1, 20)), max_size=30))
    g = Graph.from_edges(n, edges, directed=True)
    s, t = data.draw(v), data.draw(v)
    found = dijkstra(g, s, t)
    h = to_nx(g)
    if found is None:
        assert not nx.has_path(h, s, t)
    else:
        cost, path = found
        assert cost == pytest.approx(nx.dijkstra_path_length(h, s, t))
        assert cost == pytest.approx(nx.path_weight(h, path, "weight"))


@given(graphs(directed=True, max_n=7, max_edges=20), st.integers(0, 6), st.data())
def test_walk_counts_equal_matrix_power(g, k, data):
    s = data.draw(st.integers(0, g.n - 1))
    a = np.zeros((g.n, g.n), dtype=np.int64)
    for u, v, _ in g.edges():
        a[u, v] = 1
    assert walk_counts(g, s, k) == np.linalg.matrix_power(a, k)[s].tolist()


def test_walk_counts_do_not_overflow():
    g = Graph.from_edges(30, [(i, j) for i in range(30) for j in range(i + 1, 30)])
    assert sum(walk_counts(g, 0, 20)) == 29**20


def test_invalid_arguments():
    g = Graph.from_edges(2, [(0, 1)])
    with pytest.raises(ValueError):
        shortest_path(g, 0, 5)
    with pytest.raises(ValueError):
        walk_counts(g, 0, -1)
    with pytest.raises(ValueError):
        dijkstra(Graph.from_edges(2, [(0, 1, -1.0)]), 0, 1)
    assert shortest_path(g, 1, 1) == [1]
