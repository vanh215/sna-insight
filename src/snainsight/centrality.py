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
