"""B2. Đường đi ngắn nhất và đếm đường đi độ dài k (F5, T5)."""

from __future__ import annotations

import heapq

from .csr import CSR
from .weighted import WeightedGraph


def _rebuild(parent: list[int], source: int, target: int) -> list[int]:
    path = [target]
    while path[-1] != source:
        path.append(parent[path[-1]])
    return path[::-1]


def shortest_path(g: CSR, source: int, target: int) -> list[int] | None:
    """Ít cạnh nhất (BFS), O(n + m). None nếu không tới được."""
    _check(g, source, target)
    if source == target:
        return [source]
    ptr, adj = g.indptr.tolist(), g.indices.tolist()
    parent = [-1] * g.n
    parent[source] = source
    frontier = [source]
    while frontier:
        following: list[int] = []
        for u in frontier:
            for v in adj[ptr[u] : ptr[u + 1]]:
                if parent[v] == -1:
                    parent[v] = u
                    if v == target:
                        return _rebuild(parent, source, target)
                    following.append(v)
        frontier = following
    return None


def dijkstra(g: WeightedGraph, source: int, target: int) -> tuple[float, list[int]] | None:
    """Tổng trọng số nhỏ nhất (trọng số = chi phí, không âm), O((n + m) log n)."""
    _check(g, source, target)
    ptr, adj, weights = g.indptr.tolist(), g.indices.tolist(), g.weights.tolist()
    if any(w < 0 for w in weights):
        raise ValueError("Dijkstra yêu cầu trọng số không âm")
    dist = [float("inf")] * g.n
    parent = [-1] * g.n
    dist[source] = 0.0
    heap = [(0.0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if u == target:
            return d, _rebuild(parent, source, target)
        if d > dist[u]:
            continue
        for p in range(ptr[u], ptr[u + 1]):
            v, nd = adj[p], d + weights[p]
            if nd < dist[v]:
                dist[v] = nd
                parent[v] = u
                heapq.heappush(heap, (nd, v))
    return None


def walk_counts(g: CSR, source: int, k: int) -> list[int]:
    """Hàng `source` của A^k: số đường đi (walk) độ dài k từ source tới mỗi đỉnh.

    Tính bằng k lần nhân vectơ với ma trận kề thưa: O(k(n + m)) phép cộng.
    Dùng số nguyên Python nên không tràn số. Bỏ qua trọng số (A là ma trận 0/1).
    """
    _check(g, source, source)
    if k < 0:
        raise ValueError("k phải không âm")
    ptr, adj = g.indptr.tolist(), g.indices.tolist()
    row = [0] * g.n
    row[source] = 1
    for _ in range(k):
        following = [0] * g.n
        for u, count in enumerate(row):
            if count:
                for v in adj[ptr[u] : ptr[u + 1]]:
                    following[v] += count
        row = following
    return row


def _check(g: CSR, source: int, target: int) -> None:
    for v in (source, target):
        if not 0 <= v < g.n:
            raise ValueError(f"đỉnh không tồn tại: {v}")
