import networkx as nx
import pytest
from hypothesis import given
from hypothesis import strategies as st

from snainsight import Graph
from snainsight.linkpred import (
    auc,
    evaluate,
    precision_at_k,
    score_from,
    score_pairs,
    split_by_time,
)

graphs = st.integers(min_value=1, max_value=20).flatmap(
    lambda n: st.tuples(
        st.just(n),
        st.lists(st.tuples(st.integers(0, n - 1), st.integers(0, n - 1)), max_size=60),
    )
)


@given(graphs)
def test_scores_match_networkx(case: tuple[int, list[tuple[int, int]]]) -> None:
    n, edges = case
    ours = score_pairs(Graph.from_edges(n, edges))
    ref = nx.Graph()
    ref.add_nodes_from(range(n))
    ref.add_edges_from((u, v) for u, v in edges if u != v)
    pairs = [(u, v) for u, v in nx.non_edges(ref) if list(nx.common_neighbors(ref, u, v))]
    assert set(ours) == {(min(p), max(p)) for p in pairs}
    for u, v, value in nx.jaccard_coefficient(ref, pairs):
        assert ours[min(u, v), max(u, v)].jaccard == pytest.approx(value)
    for u, v, value in nx.adamic_adar_index(ref, pairs):
        assert ours[min(u, v), max(u, v)].adamic_adar == pytest.approx(value)
    for u, v in pairs:
        assert ours[min(u, v), max(u, v)].common == len(list(nx.common_neighbors(ref, u, v)))


@given(graphs)
def test_score_from_agrees_with_score_pairs(case: tuple[int, list[tuple[int, int]]]) -> None:
    n, edges = case
    g = Graph.from_edges(n, edges)
    everything = score_pairs(g)
    for source in range(n):
        expected = {
            (v if u == source else u): s for (u, v), s in everything.items() if source in (u, v)
        }
        ours = score_from(g, source)
        assert set(ours) == set(expected)
        for v, s in ours.items():
            assert s.common == expected[v].common
            assert s.jaccard == pytest.approx(expected[v].jaccard)
            assert s.adamic_adar == pytest.approx(expected[v].adamic_adar)


def test_score_from_rejects_bad_input() -> None:
    with pytest.raises(ValueError):
        score_from(Graph.from_edges(2, [(0, 1)]), 2)
    with pytest.raises(ValueError):
        score_from(Graph.from_edges(2, [(0, 1)], directed=True), 0)


scores = st.lists(st.integers(0, 5).map(float), min_size=1, max_size=20)


@given(scores, scores)
def test_auc_matches_brute_force(positive: list[float], negative: list[float]) -> None:
    wins = sum((p > q) + 0.5 * (p == q) for p in positive for q in negative)
    assert auc(positive, negative) == pytest.approx(wins / (len(positive) * len(negative)))


def test_precision_at_k() -> None:
    assert precision_at_k([(0, 1), (0, 2)], {(0, 2)}, 2) == 0.5


def test_split_by_time_keeps_test_edges_strictly_later() -> None:
    edges = [(1, 0, 1.0), (1, 2, 2.0), (2, 3, 2.0), (0, 1, 3.0), (3, 0, 4.0)]
    train, test = split_by_time(edges, 0.4)
    assert train == [(0, 1), (1, 2), (2, 3)]
    assert test == [(0, 3)]
    assert split_by_time([]) == ([], [])


def test_evaluate_finds_a_triangle_closure() -> None:
    edges = [(0, 1, 1.0), (1, 2, 1.0), (3, 4, 1.0), (0, 2, 2.0)]
    result = evaluate(8, edges, train_fraction=0.75, k=1, negatives=50)
    for metrics in result.values():
        assert metrics["precision_at_k"] == 1.0
        assert metrics["auc"] == 1.0


@pytest.mark.parametrize(
    "call",
    [
        lambda: score_pairs(Graph.from_edges(2, [(0, 1)], directed=True)),
        lambda: auc([], [1.0]),
        lambda: precision_at_k([], set(), 0),
        lambda: split_by_time([(0, 1, 1.0)], 1.0),
        lambda: evaluate(3, [(0, 1, 1.0)]),
        lambda: evaluate(3, [(0, 1, 1.0), (1, 2, 1.0), (0, 2, 2.0)], train_fraction=0.5),
    ],
)
def test_bad_input_is_rejected(call: object) -> None:
    with pytest.raises(ValueError):
        call()  # type: ignore[operator]
