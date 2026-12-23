"""T3: công thức dQ, Q khớp NetworkX, Leiden liên thông; đối chứng leidenalg (N2)."""

import igraph as ig
import leidenalg
import networkx as nx
import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from snainsight.community import algorithms, disconnected_communities, leiden, louvain, modularity
from snainsight.weighted import WeightedGraph as Graph
from strategies import graphs, to_nx

ALGORITHMS = [louvain, leiden]


def karate() -> Graph:
    return Graph.from_edges(34, nx.karate_club_graph().edges())


def nx_q(g: Graph, membership, gamma=1.0):
    groups = {}
    for v, c in enumerate(membership):
        groups.setdefault(c, set()).add(v)
    return nx.community.modularity(to_nx(g), groups.values(), weight="weight", resolution=gamma)


@given(graphs(), st.data())
def test_modularity_matches_networkx(g, data):
    membership = [data.draw(st.integers(0, 3)) for _ in range(g.n)]
    gamma = data.draw(st.sampled_from([0.5, 1.0, 2.0]))
    expected = nx_q(g, membership, gamma) if g.m else 0.0
    assert modularity(g, membership, gamma) == pytest.approx(expected)


@given(graphs(), st.data())
def test_delta_q_formula(g, data):
    """Mệnh đề 2: dQ = (k_iD - k_iC)/m - gamma k_i (S_D - S_C + k_i)/(2 m^2)."""
    if not g.m:
        return
    membership = [data.draw(st.integers(0, 3)) for _ in range(g.n)]
    i = data.draw(st.integers(0, g.n - 1))
    target = data.draw(st.integers(0, 3))
    source = membership[i]
    if target == source:
        return
    edges = list(g.edges())
    m = sum(w for *_, w in edges)
    k = [0.0] * g.n
    for u, v, w in edges:
        k[u] += w
        k[v] += w

    def link(c):
        return sum(
            w
            for u, v, w in edges
            if u != v and ((u == i and membership[v] == c) or (v == i and membership[u] == c))
        )

    def total(c):
        return sum(k[v] for v in range(g.n) if membership[v] == c)

    predicted = (link(target) - link(source)) / m - k[i] * (
        total(target) - total(source) + k[i]
    ) / (2 * m * m)
    moved = list(membership)
    moved[i] = target
    assert modularity(g, moved) - modularity(g, membership) == pytest.approx(predicted)


@pytest.mark.parametrize("algorithm", ALGORITHMS)
@given(g=graphs(max_n=20, max_edges=60), seed=st.integers(0, 50))
def test_result_is_a_local_optimum_partition(algorithm, g, seed):
    result = algorithm(g, seed=seed, engine="python")
    assert sorted(set(result.membership)) == list(range(len(result.communities)))
    assert result.modularity == pytest.approx(modularity(g, result.membership))
    assert result.modularity >= modularity(g, list(range(g.n))) - 1e-9


@given(g=graphs(max_n=30, max_edges=80), seed=st.integers(0, 100))
def test_leiden_communities_are_connected(g, seed):
    assert disconnected_communities(g, leiden(g, seed=seed, engine="python").membership) == 0


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_numba_and_python_give_identical_results(algorithm):
    g = Graph.from_edges(300, nx.powerlaw_cluster_graph(300, 4, 0.3, seed=1).edges())
    assert algorithm(g, seed=3, engine="python") == algorithm(g, seed=3, engine="numba")


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_karate_reaches_reference_quality(algorithm):
    g = karate()
    best = max(algorithm(g, seed=s).modularity for s in range(10))
    reference = leidenalg.find_partition(
        ig.Graph(34, [(u, v) for u, v, _ in g.edges()]), leidenalg.ModularityVertexPartition, seed=0
    )
    # Tối ưu đã biết của karate (không trọng số) là Q = 0.4198.
    assert reference.modularity == pytest.approx(0.4198, abs=1e-4)
    assert best == pytest.approx(0.4198, abs=1e-4)


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_two_cliques(algorithm):
    edges = [(i, j) for part in (range(5), range(5, 10)) for i in part for j in part if i < j]
    result = algorithm(Graph.from_edges(10, edges + [(4, 5)]))
    assert result.communities == [list(range(5)), list(range(5, 10))]


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_directed_graph_is_symmetrised(algorithm):
    edges = [(0, 1), (1, 0), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3)]
    result = algorithm(Graph.from_edges(6, edges, directed=True))
    assert result.communities == [[0, 1, 2], [3, 4, 5]]


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_empty_graph(algorithm):
    result = algorithm(Graph.from_edges(3, []))
    assert result.membership == [0, 1, 2] and result.modularity == 0.0


def test_bad_arguments():
    g = Graph.from_edges(2, [(0, 1)])
    with pytest.raises(ValueError):
        louvain(g, engine="gpu")
    with pytest.raises(ValueError):
        modularity(g, [0])


def test_local_moving_can_disconnect_and_refinement_repairs_it():
    """Cơ chế của T3: đỉnh cầu nối rời đi, hai nửa còn lại vẫn chung một cộng đồng."""
    a, b, d = range(1, 5), range(5, 9), range(9, 14)
    edges = [(i, j) for part in (a, b, d) for i in part for j in part if i < j]
    edges += [(0, 1), (0, 5), (0, 9), (0, 10), (0, 11)]
    g = Graph.from_edges(14, edges)
    deg = algorithms._degrees(g, algorithms._rows(g))
    m = deg.sum() / 2
    for seed in range(20):
        rng = np.random.default_rng(seed)
        comm = np.array([0] * 9 + [1] * 5, dtype=np.int64)
        algorithms._local_move(g, deg, comm, m, 1.0, rng, False)
        assert comm[0] == comm[9] and len(set(comm[1:9].tolist())) == 1
        assert disconnected_communities(g, comm.tolist()) == 1
        refined = algorithms._refine(g, deg, comm, m, 1.0, 0.01, rng, False)
        assert disconnected_communities(g, refined.tolist()) == 0
