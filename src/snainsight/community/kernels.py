"""Hai vòng lặp nóng của Louvain/Leiden.

Cùng một mã nguồn chạy theo hai cách: truyền list thì là Python thuần (mốc đối
chiếu), truyền mảng NumPy vào bản `njit` thì là bản Numba (R8). Vì vậy trong hai
hàm này chỉ dùng chỉ số, số học và `math`, không cấp phát và không dùng dict/set.
"""

from __future__ import annotations

import math
from typing import Any

EPS = 1e-12


def move_nodes(
    ptr: Any, adj: Any, wgt: Any, deg: Any, comm: Any, tot: Any, size: Any,
    queue: Any, queued: Any, empty: Any, link: Any, touched: Any,
    gamma: float, m: float,
) -> int:  # fmt: skip
    """Di chuyển đỉnh cục bộ bằng hàng đợi. Trả về số lần chuyển.

    Đầu vào: queue là một hoán vị của 0..n-1; queued toàn 1; link toàn -1.
    Mỗi lần chuyển làm Q tăng ngặt nên vòng lặp dừng.
    """
    n = len(queue)
    n_empty = 0
    for c in range(n):
        if size[c] == 0:
            empty[n_empty] = c
            n_empty += 1
    head = 0
    pending = n
    moves = 0
    scale = gamma / (2.0 * m)
    while pending > 0:
        v = queue[head]
        head = (head + 1) % n
        pending -= 1
        queued[v] = 0
        old = comm[v]

        n_touched = 0
        for p in range(ptr[v], ptr[v + 1]):
            u = adj[p]
            if u == v:
                continue
            c = comm[u]
            if link[c] < 0.0:
                link[c] = 0.0
                touched[n_touched] = c
                n_touched += 1
            link[c] += wgt[p]

        # Tách v ra khỏi cộng đồng cũ.
        tot[old] -= deg[v]
        size[old] -= 1
        if size[old] == 0:
            empty[n_empty] = old
            n_empty += 1

        best = old
        best_gain = (link[old] if link[old] > 0.0 else 0.0) - scale * tot[old] * deg[v]
        for i in range(n_touched):
            c = touched[i]
            gain = link[c] - scale * tot[c] * deg[v]
            if gain > best_gain + EPS:
                best = c
                best_gain = gain
        if best_gain < -EPS:  # đứng một mình (lợi ích 0) tốt hơn
            best = empty[n_empty - 1]

        if size[best] == 0:  # best luôn nằm trên đỉnh ngăn xếp cộng đồng rỗng
            n_empty -= 1
        comm[v] = best
        tot[best] += deg[v]
        size[best] += 1
        for i in range(n_touched):
            link[touched[i]] = -1.0

        if best != old:
            moves += 1
            for p in range(ptr[v], ptr[v + 1]):
                u = adj[p]
                if u != v and comm[u] != best and not queued[u]:
                    queue[(head + pending) % n] = u
                    pending += 1
                    queued[u] = 1
    return moves


def refine_nodes(
    ptr: Any, adj: Any, wgt: Any, deg: Any, parent: Any, parent_tot: Any,
    ref: Any, ref_tot: Any, ref_size: Any, ref_cut: Any,
    order: Any, rand: Any, link: Any, touched: Any, gains: Any,
    gamma: float, m: float, theta: float,
) -> None:  # fmt: skip
    """Pha tinh chỉnh của Leiden.

    Đầu vào: ref[v] = v, ref_tot = deg, ref_size = 1, ref_cut[v] = tổng trọng số từ v
    tới các đỉnh khác cùng cộng đồng cha, link toàn -1.
    Chỉ gộp đỉnh đơn lẻ vào cộng đồng có cạnh nối tới nó, nên mọi cộng đồng
    tinh chỉnh đều liên thông.
    """
    scale = gamma / (2.0 * m)
    for i in range(len(order)):
        v = order[i]
        own = ref[v]
        if ref_size[own] != 1:
            continue
        total = parent_tot[parent[v]]
        if ref_cut[own] < scale * deg[v] * (total - deg[v]) - EPS:
            continue  # v không gắn đủ chặt với cộng đồng cha

        n_touched = 0
        for p in range(ptr[v], ptr[v + 1]):
            u = adj[p]
            if u == v or parent[u] != parent[v]:
                continue
            c = ref[u]
            if link[c] < 0.0:
                link[c] = 0.0
                touched[n_touched] = c
                n_touched += 1
            link[c] += wgt[p]

        best_gain = 0.0  # ở yên
        for k in range(n_touched):
            c = touched[k]
            gain = link[c] - scale * ref_tot[c] * deg[v]
            well = ref_cut[c] >= scale * ref_tot[c] * (total - ref_tot[c]) - EPS
            gains[k] = gain if (well and gain >= 0.0) else -1.0
            if gains[k] > best_gain:
                best_gain = gains[k]

        # Chọn ngẫu nhiên với xác suất tỷ lệ exp(dQ / theta), dQ = gain / m.
        temperature = m * theta
        stay = math.exp(-best_gain / temperature)
        acc = stay
        for k in range(n_touched):
            if gains[k] >= 0.0:
                acc += math.exp((gains[k] - best_gain) / temperature)
        threshold = rand[i] * acc
        chosen = -1
        running = stay
        if threshold > running:
            for k in range(n_touched):
                if gains[k] >= 0.0:
                    chosen = k
                    running += math.exp((gains[k] - best_gain) / temperature)
                    if threshold <= running:
                        break

        if chosen >= 0:
            c = touched[chosen]
            ref_cut[c] += ref_cut[own] - 2.0 * link[c]
            ref_tot[c] += deg[v]
            ref_size[c] += 1
            ref_tot[own] = 0.0
            ref_size[own] = 0
            ref[v] = c
        for k in range(n_touched):
            link[touched[k]] = -1.0
