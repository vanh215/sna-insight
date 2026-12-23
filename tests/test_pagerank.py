import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from snainsight import Graph
from snainsight.pagerank import pagerank, personalized_pagerank_push

graphs = st.integers(min_value=1, max_value=15).flatmap(
    lambda n: st.tuples(
        st.just(n),
        st.lists(st.tuples(st.integers(0, n - 1), st.integers(0, n - 1)), max_size=40),
        st.booleans(),
    )
)


def exact(g: Graph, alpha: float, teleport: np.ndarray) -> np.ndarray:
    """Reference solution from the linear system (I - alpha P^T) r = (1 - alpha) teleport."""
    matrix = np.zeros((g.n, g.n))
    for u in range(g.n):
        nbrs = g.neighbors(u)
        if len(nbrs):
            matrix[nbrs, u] = 1.0 / len(nbrs)
        else:
            matrix[:, u] = teleport
    return np.linalg.solve(np.eye(g.n) - alpha * matrix, (1 - alpha) * teleport)


@given(graphs, st.sampled_from([0.5, 0.85, 0.95]))
@settings(deadline=None)
def test_power_iteration_matches_linear_solve(
    case: tuple[int, list[tuple[int, int]], bool], alpha: float
) -> None:
    n, edges, directed = case
    g = Graph.from_edges(n, edges, directed=directed)
    ours = pagerank(g, alpha)
    assert np.abs(ours - exact(g, alpha, np.full(n, 1 / n))).sum() < 1e-8
    assert ours.sum() == pytest.approx(1.0)


@given(graphs, st.data(), st.sampled_from([1e-2, 1e-4]))
@settings(deadline=None)
def test_push_error_equals_residual_mass(
    case: tuple[int, list[tuple[int, int]], bool], data: st.DataObject, eps: float
) -> None:
    n, edges, directed = case
    g = Graph.from_edges(n, edges, directed=directed)
    source = data.draw(st.integers(0, n - 1))
    p, r = personalized_pagerank_push(g, source, 0.85, eps)
    truth = exact(g, 0.85, np.eye(n)[source])
    assert np.all(truth - p >= -1e-9)
    assert (truth - p).sum() == pytest.approx(r.sum(), abs=1e-9)
    assert np.all(r < eps * np.maximum(g.degree(), 1))


def test_empty_graph() -> None:
    assert len(pagerank(Graph.from_edges(0, []))) == 0


def test_large_eps_does_no_work() -> None:
    p, r = personalized_pagerank_push(Graph.from_edges(2, [(0, 1)]), 0, eps=2.0)
    assert p.sum() == 0.0
    assert r[0] == 1.0


@pytest.mark.parametrize("kwargs", [{"alpha": 0.0}, {"alpha": 1.0}, {"tol": 0.0}])
def test_pagerank_rejects_bad_parameters(kwargs: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        pagerank(Graph.from_edges(2, [(0, 1)]), **kwargs)


@pytest.mark.parametrize("source, eps", [(5, 1e-3), (0, 0.0)])
def test_push_rejects_bad_parameters(source: int, eps: float) -> None:
    with pytest.raises(ValueError):
        personalized_pagerank_push(Graph.from_edges(2, [(0, 1)]), source, eps=eps)
