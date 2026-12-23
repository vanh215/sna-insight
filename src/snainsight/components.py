"""B2. Tarjan: thành phần liên thông mạnh, cầu, đỉnh cắt (F3, T5). Không đệ quy."""

from __future__ import annotations

import numpy as np

from .csr import CSR
from .weighted import WeightedGraph


def strongly_connected_components(g: CSR) -> list[list[int]]:
    """Tarjan 1972, O(n + m). Trả về các SCC theo thứ tự tô pô ngược.

    Với đồ thị vô hướng, kết quả chính là các thành phần liên thông.
    """
    ptr, adj = g.indptr.tolist(), g.indices.tolist()
    n = g.n
    index = [-1] * n
    low = [0] * n
    on_stack = [False] * n
    stack: list[int] = []
    result: list[list[int]] = []
    next_edge = ptr[:-1]
    counter = 0
    for root in range(n):
        if index[root] != -1:
            continue
        call = [root]
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on_stack[root] = True
        while call:
            v = call[-1]
            if next_edge[v] < ptr[v + 1]:
                w = adj[next_edge[v]]
                next_edge[v] += 1
                if index[w] == -1:
                    index[w] = low[w] = counter
                    counter += 1
                    stack.append(w)
                    on_stack[w] = True
                    call.append(w)
                elif on_stack[w]:
                    low[v] = min(low[v], index[w])
                continue
            call.pop()
            if call:
                parent = call[-1]
                low[parent] = min(low[parent], low[v])
            if low[v] == index[v]:
                component: list[int] = []
                while True:
                    w = stack.pop()
                    on_stack[w] = False
                    component.append(w)
                    if w == v:
                        break
                result.append(component)
    return result


def bridges_and_articulation_points(g: CSR) -> tuple[list[tuple[int, int]], list[int]]:
    """Cầu và đỉnh cắt của đồ thị vô hướng, O(n + m).

    Đồ thị có hướng được xét trên đồ thị vô hướng nền.
    Cạnh lặp đã được gộp trong Graph nên đồ thị ở đây là đơn (khuyên bị bỏ qua).
    """
    if g.directed:
        rows = np.repeat(np.arange(g.n), np.diff(g.indptr))
        pairs = zip(rows.tolist(), g.indices.tolist(), strict=True)
        g = WeightedGraph.from_edges(g.n, pairs)
    ptr, adj = g.indptr.tolist(), g.indices.tolist()
    n = g.n
    disc = [-1] * n
    low = [0] * n
    parent = [-1] * n
    next_edge = ptr[:-1]
    bridges: list[tuple[int, int]] = []
    cut: set[int] = set()
    timer = 0
    for root in range(n):
        if disc[root] != -1:
            continue
        disc[root] = low[root] = timer
        timer += 1
        root_children = 0
        call = [root]
        while call:
            v = call[-1]
            if next_edge[v] < ptr[v + 1]:
                w = adj[next_edge[v]]
                next_edge[v] += 1
                if disc[w] == -1:
                    parent[w] = v
                    disc[w] = low[w] = timer
                    timer += 1
                    if v == root:
                        root_children += 1
                    call.append(w)
                elif w != parent[v]:
                    low[v] = min(low[v], disc[w])
                continue
            call.pop()
            p = parent[v]
            if p == -1:
                continue
            low[p] = min(low[p], low[v])
            if low[v] > disc[p]:
                bridges.append((min(p, v), max(p, v)))
            if p != root and low[v] >= disc[p]:
                cut.add(p)
        if root_children >= 2:
            cut.add(root)
    return sorted(bridges), sorted(cut)
