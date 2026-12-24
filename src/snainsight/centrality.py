"""Centrality measures. Owner: Trưởng nhóm (task A3)."""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
import numpy.typing as npt
from numba import njit

from snainsight import centrality_kernels as kernels
from snainsight.graph import Graph
from snainsight.traversal import bfs_distances

FloatArray = npt.NDArray[np.float64]

ENGINES = ("auto", "python", "numba")

# Compiled on first use (about a second each), then reused for the rest of the process.
_dependency_jit = njit(cache=False)(kernels.dependency_sums)
_distance_jit = njit(cache=False)(kernels.distance_sums)


def _use_numba(engine: str) -> bool:
    if engine not in ENGINES:
        raise ValueError(f"engine must be one of {ENGINES}")
    return engine != "python"


def _rescale(g: Graph, scores: FloatArray, normalized: bool) -> FloatArray:
    """Turn sums over ordered pairs into NetworkX's scaling."""
    if normalized:
        if g.n > 2:
            scores /= (g.n - 1) * (g.n - 2)
    elif not g.directed:
        scores /= 2.0
    return scores


def degree_centrality(g: Graph) -> FloatArray:
    """deg(v) / (n - 1). Returns zeros when n <= 1 (the ratio is undefined there)."""
    if g.n <= 1:
        return np.zeros(g.n, dtype=np.float64)
    return g.degree().astype(np.float64) / (g.n - 1)


def betweenness_centrality(
    g: Graph, normalized: bool = True, engine: str = "auto"
) -> FloatArray:
    """Exact betweenness centrality by Brandes' algorithm (2001), unweighted graphs.

    C_B(v) = sum over s != v != t of sigma_st(v) / sigma_st, where sigma_st is the number of
    shortest s-t paths and sigma_st(v) the number of those passing through v.

    For every source s, one BFS computes dist, sigma (path counts) and the predecessor lists P.
    Vertices are then processed in non-increasing distance from s, accumulating the dependency

        delta_s(v) = sum over w with v in P[w] of  sigma_sv / sigma_sw * (1 + delta_s(w)).

    Total cost O(n m) time and O(n + m) memory. Works for directed and undirected graphs and
    follows NetworkX's scaling: ``normalized=True`` divides by (n-1)(n-2); otherwise undirected
    scores are halved because every unordered pair is counted from both ends.

    ``engine="python"`` is the list-based reference below; ``"numba"`` (and ``"auto"``) run the
    compiled kernel in ``centrality_kernels``.
    """
    n = g.n
    scores = np.zeros(n, dtype=np.float64)
    if _use_numba(engine):
        _dependency_jit(g.indptr, g.indices, np.arange(n, dtype=np.int64), scores)
        return _rescale(g, scores, normalized)
    for s in range(n):
        order: list[int] = []  # vertices in the order BFS reaches them
        preds: list[list[int]] = [[] for _ in range(n)]
        sigma = np.zeros(n, dtype=np.float64)
        dist = np.full(n, -1, dtype=np.int64)
        sigma[s] = 1.0
        dist[s] = 0
        queue = [s]
        head = 0
        while head < len(queue):
            w = queue[head]
            head += 1
            order.append(w)
            for x in g.neighbors(w):
                v = int(x)
                if dist[v] < 0:
                    dist[v] = dist[w] + 1
                    queue.append(v)
                if dist[v] == dist[w] + 1:
                    sigma[v] += sigma[w]
                    preds[v].append(w)
        delta = np.zeros(n, dtype=np.float64)
        for w in reversed(order):
            for v in preds[w]:
                delta[v] += sigma[v] / sigma[w] * (1.0 + delta[w])
            if w != s:
                scores[w] += delta[w]
    return _rescale(g, scores, normalized)


def betweenness_from_sources(
    g: Graph, sources: Sequence[int] | npt.NDArray[np.int64], normalized: bool = True
) -> FloatArray:
    """Betweenness estimated from the given sources only: (n / k) * sum of delta_s(v).

    With k uniformly random sources the estimate is unbiased; with every vertex exactly once
    it is the exact value. Costs O(k (n + m)).
    """
    chosen = np.asarray(sources, dtype=np.int64)
    if chosen.size == 0:
        raise ValueError("at least one source is required")
    if chosen.min() < 0 or chosen.max() >= g.n:
        raise ValueError(f"sources must be in 0..{g.n - 1}")
    scores = np.zeros(g.n, dtype=np.float64)
    _dependency_jit(g.indptr, g.indices, chosen, scores)
    scores *= g.n / chosen.size
    return _rescale(g, scores, normalized)


def betweenness_sampled(g: Graph, k: int, seed: int = 0, normalized: bool = True) -> FloatArray:
    """Approximate betweenness from ``k`` sources drawn uniformly with replacement."""
    if k < 1:
        raise ValueError("k must be at least 1")
    if g.n == 0:
        return np.zeros(0, dtype=np.float64)
    sources = np.random.default_rng(seed).integers(0, g.n, size=k)
    return betweenness_from_sources(g, sources, normalized)


def sample_size(n: int, eps: float, delta: float) -> int:
    """Sources needed so that, with probability at least 1 - delta, every *normalized* score
    is within ``eps`` of the exact one (Hoeffding + union bound, docs/proofs/brandes.md)."""
    if n < 2 or eps <= 0 or not 0 < delta < 1:
        raise ValueError("need n >= 2, eps > 0 and 0 < delta < 1")
    return math.ceil((n / (n - 1)) ** 2 * math.log(2 * n / delta) / (2 * eps**2))


def closeness_centrality(g: Graph, engine: str = "auto") -> FloatArray:
    """Closeness with the Wasserman-Faust correction for disconnected graphs.

    For a vertex v that reaches r vertices (counting v itself) with total distance S:

        CC(v) = (r - 1) / S * (r - 1) / (n - 1)

    On a connected graph r = n, so this equals the textbook (n - 1) / S. An isolated vertex
    gets 0. This matches NetworkX's default, which lets us cross-check results (requirement N1).
    Undirected graphs only. Runs one BFS per vertex: O(n (n + m)).
    """
    use_numba = _use_numba(engine)
    if g.directed:
        raise ValueError("closeness_centrality supports undirected graphs only")
    n = g.n
    result = np.zeros(n, dtype=np.float64)
    if n <= 1:
        return result
    if use_numba:
        reached_count = np.zeros(n, dtype=np.int64)
        totals = np.zeros(n, dtype=np.int64)
        _distance_jit(g.indptr, g.indices, reached_count, totals)
        others = (reached_count - 1).astype(np.float64)
        np.divide(others * others, totals * (n - 1.0), out=result, where=totals > 0)
        return result
    for v in range(n):
        dist = bfs_distances(g, v)
        reached = dist >= 0
        r = int(reached.sum())
        total = int(dist[reached].sum())
        if total > 0:
            result[v] = (r - 1) / total * (r - 1) / (n - 1)
    return result
