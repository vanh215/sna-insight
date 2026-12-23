"""PageRank: power iteration and local push (Andersen, Chung, Lang 2006)."""

from __future__ import annotations

import numpy as np
import numpy.typing as npt

from snainsight.graph import Graph

FloatArray = npt.NDArray[np.float64]


def _check_alpha(alpha: float) -> None:
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must be in (0, 1)")


def pagerank(g: Graph, alpha: float = 0.85, tol: float = 1e-10) -> FloatArray:
    """Solve r = alpha * P^T r + (1 - alpha) / n by power iteration.

    Vertices without out-edges spread their mass uniformly. The update is a contraction in L1
    with factor alpha, so ||r - r*||_1 <= alpha / (1 - alpha) * ||r - r_prev||_1; we stop when
    that bound is below ``tol``.
    """
    _check_alpha(alpha)
    if tol <= 0:
        raise ValueError("tol must be positive")
    n = g.n
    if n == 0:
        return np.zeros(0, dtype=np.float64)
    degree = g.degree()
    dangling = degree == 0
    sources = np.repeat(np.arange(n), degree)
    rank = np.full(n, 1.0 / n)
    while True:
        share = rank[sources] / degree[sources]
        spread = np.bincount(g.indices, weights=share, minlength=n)
        new = alpha * (spread + rank[dangling].sum() / n) + (1.0 - alpha) / n
        error_bound = alpha / (1.0 - alpha) * np.abs(new - rank).sum()
        rank = new
        if error_bound < tol:
            return np.asarray(rank, dtype=np.float64)


def personalized_pagerank_push(
    g: Graph, source: int, alpha: float = 0.85, eps: float = 1e-6
) -> tuple[FloatArray, FloatArray]:
    """Approximate personalised PageRank from ``source``; returns (estimate p, residual r).

    Invariant: ppr(source) = p + sum_u r[u] * ppr(u), hence ||ppr(source) - p||_1 = sum(r).
    On exit r[u] < eps * max(deg(u), 1). Each push moves at least (1 - alpha) * eps * deg(u)
    into p, so the total work is O(1 / (eps * (1 - alpha))), independent of the graph size
    (apart from allocating the two output arrays).
    """
    _check_alpha(alpha)
    if eps <= 0:
        raise ValueError("eps must be positive")
    if not 0 <= source < g.n:
        raise ValueError(f"source {source} is outside 0..{g.n - 1}")
    degree = g.degree()
    p = np.zeros(g.n, dtype=np.float64)
    r = np.zeros(g.n, dtype=np.float64)
    r[source] = 1.0

    def threshold(u: int) -> float:
        return eps * max(int(degree[u]), 1)

    queue = [source] if r[source] >= threshold(source) else []
    queued = set(queue)
    head = 0
    while head < len(queue):
        u = queue[head]
        head += 1
        queued.discard(u)
        mass = r[u]
        r[u] = 0.0
        p[u] += (1.0 - alpha) * mass
        # A vertex without out-edges sends the walk back to the source.
        targets = [int(v) for v in g.neighbors(u)] or [source]
        for v in targets:
            r[v] += alpha * mass / len(targets)
            if v not in queued and r[v] >= threshold(v):
                queue.append(v)
                queued.add(v)
    return p, r
