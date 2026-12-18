"""Graph traversal. Owner: Trưởng nhóm (task A2)."""

from __future__ import annotations

import numpy as np

from snainsight.graph import Graph, IntArray


def bfs_distances(g: Graph, source: int) -> IntArray:
    """Shortest-path length (in edges) from ``source`` to every vertex; -1 if unreachable.

    Invariant: vertices leave the queue in non-decreasing order of distance, and when a vertex
    is dequeued its ``dist`` value is already final. Runs in O(n + m).
    """
    if not 0 <= source < g.n:
        raise ValueError(f"source {source} is outside 0..{g.n - 1}")
    dist = np.full(g.n, -1, dtype=np.int64)
    dist[source] = 0
    queue = [source]
    head = 0
    while head < len(queue):
        u = queue[head]
        head += 1
        for v in g.neighbors(u):
            if dist[v] == -1:
                dist[v] = dist[u] + 1
                queue.append(int(v))
    return dist