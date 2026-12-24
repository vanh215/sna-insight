"""Centrality measures. Owner: Trưởng nhóm (task A3)."""

from __future__ import annotations

import math
import threading
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import numpy.typing as npt
from numba import njit

from snainsight import centrality_kernels as kernels
from snainsight.graph import Graph, IntArray
from snainsight.jit import CACHE
from snainsight.traversal import bfs_distances

FloatArray = npt.NDArray[np.float64]

ENGINES = ("auto", "python", "numba")

# Compiled on first use (about a second each), then reused for the rest of the process.
# nogil lets several threads run a kernel at once on the same graph.
_dependency_jit = njit(cache=CACHE, nogil=True)(kernels.dependency_sums)
_distance_jit = njit(cache=CACHE, nogil=True)(kernels.distance_sums)
_pivot_jit = njit(cache=CACHE, nogil=True)(kernels.pivot_sums)

# More chunks than threads, so that a thread that drew cheap sources picks up more work.
_CHUNKS_PER_THREAD = 8


def _chunks(sources: npt.NDArray[np.int64], threads: int) -> list[npt.NDArray[np.int64]]:
    return np.array_split(sources, min(len(sources), threads * _CHUNKS_PER_THREAD))


def _check_threads(threads: int) -> None:
    if threads < 1:
        raise ValueError("threads must be at least 1")


def _dependencies(g: Graph, sources: npt.NDArray[np.int64], threads: int) -> FloatArray:
    """Sum of delta_s(v) over ``sources``. Each thread adds into its own array."""
    scores = np.zeros(g.n, dtype=np.float64)
    if threads == 1 or len(sources) < 2:
        _dependency_jit(g.indptr, g.indices, sources, scores)
        return scores
    local = threading.local()
    parts: list[FloatArray] = []

    def work(chunk: npt.NDArray[np.int64]) -> None:
        if not hasattr(local, "scores"):
            local.scores = np.zeros(g.n, dtype=np.float64)
            parts.append(local.scores)
        _dependency_jit(g.indptr, g.indices, chunk, local.scores)

    with ThreadPoolExecutor(threads) as pool:
        list(pool.map(work, _chunks(sources, threads)))
    for part in parts:
        scores += part
    return scores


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
    g: Graph,
    sources: Sequence[int] | npt.NDArray[np.int64],
    normalized: bool = True,
    threads: int = 1,
) -> FloatArray:
    """Betweenness estimated from the given sources only: (n / k) * sum of delta_s(v).

    With k uniformly random sources the estimate is unbiased; with every vertex exactly once
    it is the exact value. Costs O(k (n + m)). ``threads`` splits the sources over several
    threads; each needs its own O(n) working memory.
    """
    _check_threads(threads)
    chosen = np.asarray(sources, dtype=np.int64)
    if chosen.size == 0:
        raise ValueError("at least one source is required")
    if chosen.min() < 0 or chosen.max() >= g.n:
        raise ValueError(f"sources must be in 0..{g.n - 1}")
    scores = _dependencies(g, chosen, threads)
    scores *= g.n / chosen.size
    return _rescale(g, scores, normalized)


def betweenness_sampled(
    g: Graph, k: int, seed: int = 0, normalized: bool = True, threads: int = 1
) -> FloatArray:
    """Approximate betweenness from ``k`` sources drawn uniformly with replacement."""
    if k < 1:
        raise ValueError("k must be at least 1")
    if g.n == 0:
        return np.zeros(0, dtype=np.float64)
    sources = np.random.default_rng(seed).integers(0, g.n, size=k)
    return betweenness_from_sources(g, sources, normalized, threads)


def closeness_from_sources(
    g: Graph, sources: Sequence[int] | npt.NDArray[np.int64], threads: int = 1
) -> FloatArray:
    """Closeness estimated from BFS runs started at the given pivot vertices only.

    For a vertex v reached by c of the k pivots with total distance s, the size of its
    component is estimated by r = n c / k and its distance sum by S = n s / k, which are put
    into the formula of ``closeness_centrality``. With every vertex exactly once this is the
    exact value. Undirected graphs only; costs O(k (n + m)).
    """
    _check_threads(threads)
    if g.directed:
        raise ValueError("closeness_from_sources supports undirected graphs only")
    chosen = np.asarray(sources, dtype=np.int64)
    if chosen.size == 0:
        raise ValueError("at least one source is required")
    if chosen.min() < 0 or chosen.max() >= g.n:
        raise ValueError(f"sources must be in 0..{g.n - 1}")
    n = g.n
    result = np.zeros(n, dtype=np.float64)
    if n <= 1:
        return result
    local = threading.local()
    parts: list[tuple[IntArray, IntArray]] = []

    def work(chunk: IntArray) -> None:
        if not hasattr(local, "sums"):
            local.sums = (np.zeros(n, dtype=np.int64), np.zeros(n, dtype=np.int64))
            parts.append(local.sums)
        _pivot_jit(g.indptr, g.indices, chunk, *local.sums)

    with ThreadPoolExecutor(threads) as pool:
        list(pool.map(work, _chunks(chosen, threads)))
    reached = sum(part[0] for part in parts) * (n / chosen.size)
    totals = sum(part[1] for part in parts) * (n / chosen.size)
    others = np.maximum(reached - 1.0, 0.0)
    np.divide(others * others, totals * (n - 1.0), out=result, where=totals > 0)
    return result


def closeness_sampled(g: Graph, k: int, seed: int = 0, threads: int = 1) -> FloatArray:
    """Approximate closeness from ``k`` pivots drawn uniformly with replacement."""
    if k < 1:
        raise ValueError("k must be at least 1")
    if g.n == 0:
        return np.zeros(0, dtype=np.float64)
    sources = np.random.default_rng(seed).integers(0, g.n, size=k)
    return closeness_from_sources(g, sources, threads)


def sample_size(n: int, eps: float, delta: float) -> int:
    """Sources needed so that, with probability at least 1 - delta, every *normalized* score
    is within ``eps`` of the exact one (Hoeffding + union bound, docs/proofs/brandes.md)."""
    if n < 2 or eps <= 0 or not 0 < delta < 1:
        raise ValueError("need n >= 2, eps > 0 and 0 < delta < 1")
    return math.ceil((n / (n - 1)) ** 2 * math.log(2 * n / delta) / (2 * eps**2))


def closeness_centrality(g: Graph, engine: str = "auto", threads: int = 1) -> FloatArray:
    """Closeness with the Wasserman-Faust correction for disconnected graphs.

    For a vertex v that reaches r vertices (counting v itself) with total distance S:

        CC(v) = (r - 1) / S * (r - 1) / (n - 1)

    On a connected graph r = n, so this equals the textbook (n - 1) / S. An isolated vertex
    gets 0. This matches NetworkX's default, which lets us cross-check results (requirement N1).
    Undirected graphs only. Runs one BFS per vertex: O(n (n + m)).
    """
    use_numba = _use_numba(engine)
    _check_threads(threads)
    if g.directed:
        raise ValueError("closeness_centrality supports undirected graphs only")
    n = g.n
    result = np.zeros(n, dtype=np.float64)
    if n <= 1:
        return result
    if use_numba:
        reached_count = np.zeros(n, dtype=np.int64)
        totals = np.zeros(n, dtype=np.int64)
        sources = np.arange(n, dtype=np.int64)
        if threads == 1:
            _distance_jit(g.indptr, g.indices, sources, reached_count, totals)
        else:  # every source writes its own entry, so the threads can share both arrays
            with ThreadPoolExecutor(threads) as pool:
                list(
                    pool.map(
                        lambda chunk: _distance_jit(
                            g.indptr, g.indices, chunk, reached_count, totals
                        ),
                        _chunks(sources, threads),
                    )
                )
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
