"""Array kernels for Brandes and closeness (task A3, requirement R8).

Each function is valid plain Python and is also compiled with Numba in ``centrality.py``.
Only NumPy arrays and scalars are used, and results are written into arrays given by the caller.
"""

from __future__ import annotations

import numpy as np

from snainsight.graph import IntArray


def dependency_sums(indptr: IntArray, indices: IntArray, sources: IntArray, scores) -> None:  # type: ignore[no-untyped-def]
    """Add delta_s(v) to ``scores[v]`` for every s in ``sources`` and v != s.

    Predecessor lists are not stored: walking the BFS order backwards, v takes
    sigma_v / sigma_w * (1 + delta_w) from every out-neighbour w with dist_w == dist_v + 1,
    which is the dependency formula read from v's side. Works for directed graphs too.
    """
    n = len(indptr) - 1
    dist = np.full(n, -1)
    sigma = np.zeros(n)
    delta = np.zeros(n)
    order = np.empty(n, dtype=np.int64)  # BFS queue, kept as the visiting order
    for s in sources:
        dist[s] = 0
        sigma[s] = 1.0
        order[0] = s
        head, tail = 0, 1
        while head < tail:
            v = order[head]
            head += 1
            for w in indices[indptr[v] : indptr[v + 1]]:
                if dist[w] < 0:
                    dist[w] = dist[v] + 1
                    order[tail] = w
                    tail += 1
                if dist[w] == dist[v] + 1:
                    sigma[w] += sigma[v]
        for i in range(tail - 1, -1, -1):
            v = order[i]
            for w in indices[indptr[v] : indptr[v + 1]]:
                if dist[w] == dist[v] + 1:
                    delta[v] += sigma[v] / sigma[w] * (1.0 + delta[w])
            if v != s:
                scores[v] += delta[v]
        for i in range(tail):  # reset only what this source touched
            v = order[i]
            dist[v] = -1
            sigma[v] = 0.0
            delta[v] = 0.0


def pivot_sums(
    indptr: IntArray, indices: IntArray, sources: IntArray, reached: IntArray, total: IntArray
) -> None:
    """One BFS per source s; for every v it reaches, add 1 to ``reached[v]`` and d(s, v) to
    ``total[v]``. On an undirected graph d(s, v) = d(v, s), so these are partial closeness sums."""
    n = len(indptr) - 1
    dist = np.full(n, -1)
    order = np.empty(n, dtype=np.int64)
    for s in sources:
        dist[s] = 0
        order[0] = s
        head, tail = 0, 1
        while head < tail:
            v = order[head]
            head += 1
            reached[v] += 1
            total[v] += dist[v]
            for w in indices[indptr[v] : indptr[v + 1]]:
                if dist[w] < 0:
                    dist[w] = dist[v] + 1
                    order[tail] = w
                    tail += 1
        for i in range(tail):
            dist[order[i]] = -1


def distance_sums(
    indptr: IntArray, indices: IntArray, sources: IntArray, reached: IntArray, total: IntArray
) -> None:
    """For every s in ``sources``: ``reached[s]`` = vertices reachable from s (itself included)
    and ``total[s]`` = sum of the distances to them. One BFS per source."""
    n = len(indptr) - 1
    dist = np.full(n, -1)
    order = np.empty(n, dtype=np.int64)
    for s in sources:
        dist[s] = 0
        order[0] = s
        head, tail = 0, 1
        distance = 0
        while head < tail:
            v = order[head]
            head += 1
            distance += dist[v]
            for w in indices[indptr[v] : indptr[v + 1]]:
                if dist[w] < 0:
                    dist[w] = dist[v] + 1
                    order[tail] = w
                    tail += 1
        reached[s] = tail
        total[s] = distance
        for i in range(tail):
            dist[order[i]] = -1
