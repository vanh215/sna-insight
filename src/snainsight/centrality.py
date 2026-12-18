"""Centrality measures. Owner: Trưởng nhóm (task A3)."""

from __future__ import annotations

import numpy as np
import numpy.typing as npt

from snainsight.graph import Graph
from snainsight.traversal import bfs_distances

FloatArray = npt.NDArray[np.float64]


def degree_centrality(g: Graph) -> FloatArray:
    """deg(v) / (n - 1). Returns zeros when n <= 1 (the ratio is undefined there)."""
    if g.n <= 1:
        return np.zeros(g.n, dtype=np.float64)
    return g.degree().astype(np.float64) / (g.n - 1)


def betweenness_centrality(g: Graph, normalized: bool = True) -> FloatArray:
    """Exact betweenness centrality by Brandes' algorithm (2001), unweighted graphs.

    C_B(v) = sum over s != v != t of sigma_st(v) / sigma_st, where sigma_st is the number of
    shortest s-t paths and sigma_st(v) the number of those passing through v.

    For every source s, one BFS computes dist, sigma (path counts) and the predecessor lists P.
    Vertices are then processed in non-increasing distance from s, accumulating the dependency

        delta_s(v) = sum over w with v in P[w] of  sigma_sv / sigma_sw * (1 + delta_s(w)).

    Total cost O(n m) time and O(n + m) memory. Works for directed and undirected graphs and
    follows NetworkX's scaling: ``normalized=True`` divides by (n-1)(n-2); otherwise undirected
    scores are halved because every unordered pair is counted from both ends.
    """
    n = g.n
    scores = np.zeros(n, dtype=np.float64)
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
    if normalized:
        if n > 2:
            scores /= (n - 1) * (n - 2)
    elif not g.directed:
        scores /= 2.0
    return scores


def closeness_centrality(g: Graph) -> FloatArray:
    """Closeness with the Wasserman-Faust correction for disconnected graphs.

    For a vertex v that reaches r vertices (counting v itself) with total distance S:

        CC(v) = (r - 1) / S * (r - 1) / (n - 1)

    On a connected graph r = n, so this equals the textbook (n - 1) / S. An isolated vertex
    gets 0. This matches NetworkX's default, which lets us cross-check results (requirement N1).
    Undirected graphs only. Runs one BFS per vertex: O(n (n + m)).
    """
    if g.directed:
        raise ValueError("closeness_centrality supports undirected graphs only")
    n = g.n
    result = np.zeros(n, dtype=np.float64)
    if n <= 1:
        return result
    for v in range(n):
        dist = bfs_distances(g, v)
        reached = dist >= 0
        r = int(reached.sum())
        total = int(dist[reached].sum())
        if total > 0:
            result[v] = (r - 1) / total * (r - 1) / (n - 1)
    return result
