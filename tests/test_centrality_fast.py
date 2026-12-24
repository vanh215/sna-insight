"""Numba kernels and sampled betweenness (task A3: R8, T1, N3)."""

import networkx as nx
import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from snainsight import Graph, centrality_kernels
from snainsight.centrality import (
    betweenness_centrality,
    betweenness_from_sources,
    betweenness_sampled,
    closeness_centrality,
    closeness_from_sources,
    closeness_sampled,
    sample_size,
)

cases = st.integers(min_value=1, max_value=20).flatmap(
    lambda n: st.tuples(
        st.just(n),
        st.lists(st.tuples(st.integers(0, n - 1), st.integers(0, n - 1)), max_size=50),
    )
)


@settings(deadline=None)  # the first call compiles the kernel
@given(cases, st.booleans(), st.booleans())
def test_betweenness_engines_agree(
    case: tuple[int, list[tuple[int, int]]], directed: bool, normalized: bool
) -> None:
    g = Graph.from_edges(*case, directed=directed)
    assert np.allclose(
        betweenness_centrality(g, normalized, engine="numba"),
        betweenness_centrality(g, normalized, engine="python"),
    )


@settings(deadline=None)
@given(cases)
def test_closeness_engines_agree(case: tuple[int, list[tuple[int, int]]]) -> None:
    g = Graph.from_edges(*case)
    assert np.allclose(
        closeness_centrality(g, engine="numba"), closeness_centrality(g, engine="python")
    )


@given(cases, st.booleans())
def test_uncompiled_kernels_match_reference(
    case: tuple[int, list[tuple[int, int]]], directed: bool
) -> None:
    """The kernels are ordinary Python functions too, so their logic is testable and covered."""
    n, edges = case
    g = Graph.from_edges(n, edges, directed=directed)
    scores = np.zeros(n)
    centrality_kernels.dependency_sums(g.indptr, g.indices, np.arange(n), scores)
    expected = betweenness_centrality(g, normalized=False, engine="python")
    assert np.allclose(scores, expected if directed else 2 * expected)

    reached = np.zeros(n, dtype=np.int64)
    total = np.zeros(n, dtype=np.int64)
    centrality_kernels.distance_sums(g.indptr, g.indices, np.arange(n), reached, total)
    ref = nx.DiGraph() if directed else nx.Graph()
    ref.add_nodes_from(range(n))
    ref.add_edges_from((u, v) for u, v in edges if u != v)
    for v in range(n):
        lengths = nx.single_source_shortest_path_length(ref, v)
        assert (reached[v], total[v]) == (len(lengths), sum(lengths.values()))


@pytest.mark.parametrize("function", [betweenness_centrality, closeness_centrality])
def test_unknown_engine_is_rejected(function) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(ValueError):
        function(Graph.from_edges(2, [(0, 1)]), engine="gpu")


@settings(deadline=None)
@given(cases, st.booleans())
def test_every_source_once_is_exact_and_one_source_is_unbiased(
    case: tuple[int, list[tuple[int, int]]], directed: bool
) -> None:
    n, edges = case
    g = Graph.from_edges(n, edges, directed=directed)
    exact = betweenness_centrality(g)
    assert np.allclose(betweenness_from_sources(g, range(n)), exact)
    # E[estimate] over a uniformly random single source equals the exact value.
    mean = sum(betweenness_from_sources(g, [s]) for s in range(n)) / n
    assert np.allclose(mean, exact)


def test_sampled_betweenness_is_reproducible_and_within_the_hoeffding_bound() -> None:
    ref = nx.gnm_random_graph(200, 600, seed=1)
    g = Graph.from_edges(200, ref.edges())
    exact = betweenness_centrality(g)
    k = sample_size(g.n, eps=0.05, delta=0.01)
    estimate = betweenness_sampled(g, k, seed=7)
    assert np.array_equal(estimate, betweenness_sampled(g, k, seed=7))
    assert np.abs(estimate - exact).max() <= 0.05


def test_sample_size_formula() -> None:
    # k >= (n / (n - 1))^2 * ln(2 n / delta) / (2 eps^2)
    assert sample_size(1000, eps=0.05, delta=0.1) == 1985


@pytest.mark.parametrize("n, eps, delta", [(1, 0.1, 0.1), (10, 0.0, 0.1), (10, 0.1, 1.0)])
def test_sample_size_rejects_bad_input(n: int, eps: float, delta: float) -> None:
    with pytest.raises(ValueError):
        sample_size(n, eps, delta)


@settings(deadline=None)
@given(cases, st.integers(2, 5))
def test_threads_give_the_same_result(
    case: tuple[int, list[tuple[int, int]]], threads: int
) -> None:
    n, edges = case
    g = Graph.from_edges(n, edges)
    assert np.allclose(closeness_centrality(g, threads=threads), closeness_centrality(g))
    assert np.allclose(
        betweenness_from_sources(g, range(n), threads=threads), betweenness_centrality(g)
    )


def test_threads_must_be_positive() -> None:
    g = Graph.from_edges(3, [(0, 1)])
    with pytest.raises(ValueError):
        closeness_centrality(g, threads=0)
    with pytest.raises(ValueError):
        betweenness_from_sources(g, [0], threads=0)


@settings(deadline=None)
@given(cases, st.integers(1, 3))
def test_closeness_from_every_source_once_is_exact(
    case: tuple[int, list[tuple[int, int]]], threads: int
) -> None:
    n, edges = case
    g = Graph.from_edges(n, edges)  # may be disconnected
    estimate = closeness_from_sources(g, range(n), threads=threads)
    assert np.allclose(estimate, closeness_centrality(g))


@settings(deadline=None)
@given(cases)
def test_uncompiled_pivot_kernel_matches_networkx(case: tuple[int, list[tuple[int, int]]]) -> None:
    n, edges = case
    g = Graph.from_edges(n, edges)
    reached = np.zeros(n, dtype=np.int64)
    total = np.zeros(n, dtype=np.int64)
    centrality_kernels.pivot_sums(g.indptr, g.indices, np.arange(n), reached, total)
    ref = nx.Graph((u, v) for u, v in edges if u != v)
    ref.add_nodes_from(range(n))
    for v in range(n):
        lengths = nx.single_source_shortest_path_length(ref, v)
        assert (reached[v], total[v]) == (len(lengths), sum(lengths.values()))


def test_sampled_closeness_is_reproducible_and_close_to_exact() -> None:
    g = Graph.from_edges(300, nx.connected_watts_strogatz_graph(300, 6, 0.1, seed=3).edges())
    estimate = closeness_sampled(g, 200, seed=5)
    assert np.array_equal(estimate, closeness_sampled(g, 200, seed=5))
    exact = closeness_centrality(g)
    assert np.abs(estimate - exact).max() <= 0.1 * exact.max()


def test_closeness_sampling_rejects_bad_input() -> None:
    g = Graph.from_edges(3, [(0, 1)])
    with pytest.raises(ValueError):
        closeness_sampled(g, 0)
    with pytest.raises(ValueError):
        closeness_from_sources(g, [3])
    with pytest.raises(ValueError):
        closeness_from_sources(Graph.from_edges(3, [(0, 1)], directed=True), [0])
    assert list(closeness_sampled(Graph.from_edges(0, []), 5)) == []
    assert list(closeness_from_sources(Graph.from_edges(1, []), [0])) == [0.0]


def test_sampling_rejects_bad_input() -> None:
    g = Graph.from_edges(3, [(0, 1)])
    with pytest.raises(ValueError):
        betweenness_sampled(g, 0)
    with pytest.raises(ValueError):
        betweenness_from_sources(g, [])
    with pytest.raises(ValueError):
        betweenness_from_sources(g, [3])
    assert list(betweenness_sampled(Graph.from_edges(0, []), 5)) == []
