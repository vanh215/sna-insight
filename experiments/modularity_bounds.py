"""M4: cận trên của độ đo mô-đun bằng quy hoạch tuyến tính (nới lỏng phân hoạch clique).

Biến x_ij thuộc [0, 1] cho mỗi cặp i < j ("cùng cộng đồng"), ràng buộc bắc cầu
x_ij + x_jk - x_ik <= 1, chỉ thêm khi bị vi phạm. Nghiệm tối ưu của bài nới lỏng là
cận trên UB; nghiệm Louvain/Leiden là cận dưới LB. UB = LB thì LB là tối ưu.
Bộ giải HiGHS (qua SciPy) chỉ dùng để chứng nhận, không thuộc lõi (R1).
Đồ thị lấy từ NetworkX.
"""

from __future__ import annotations

import time

import networkx as nx
import numpy as np
from _common import machine, save
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

from snainsight.community import leiden, louvain
from snainsight.weighted import WeightedGraph

TOLERANCE = 1e-7
CUTS_PER_ROUND = 3000


def upper_bound(g: WeightedGraph, time_limit: float = 600) -> tuple[float, bool, int]:
    """Trả về (cận trên, đã thỏa mọi ràng buộc bắc cầu chưa, số vòng)."""
    n = g.n
    a = np.zeros((n, n))
    for u, v, w in g.edges():
        a[u, v] += w
        a[v, u] += w  # khuyên được tính hai lần vào bậc
    k = a.sum(axis=1)
    two_m = k.sum()
    b = a - np.outer(k, k) / two_m
    iu = np.triu_indices(n, 1)
    var = np.full((n, n), -1)
    var[iu] = np.arange(len(iu[0]))
    var = np.maximum(var, var.T)
    cost = -2 * b[iu] / two_m
    constant = float(np.trace(b) / two_m)

    cuts: dict[tuple[int, int, int], None] = {}
    start = time.perf_counter()
    rounds = 0
    while True:
        rounds += 1
        matrix = None
        if cuts:
            triples = np.array(list(cuts))
            rows = np.repeat(np.arange(len(triples)), 3)
            values = np.tile([1.0, 1.0, -1.0], len(triples))
            matrix = coo_matrix((values, (rows, triples.ravel())), (len(triples), len(cost)))
        result = linprog(
            cost,
            A_ub=matrix,
            b_ub=np.ones(len(cuts)) if cuts else None,
            bounds=(0, 1),
            method="highs",
        )
        if result.status != 0:
            raise RuntimeError(result.message)
        x = np.zeros((n, n))
        x[iu] = result.x
        x += x.T

        violated = []
        for j in range(n):  # j là đỉnh giữa: x_ij + x_jk - x_ik <= 1
            excess = x[:, j][:, None] + x[j, :][None, :] - x - 1
            excess[j, :] = excess[:, j] = 0
            i_idx, k_idx = np.nonzero(np.triu(excess, 1) > TOLERANCE)
            violated += [
                (excess[i, q], (int(var[i, j]), int(var[j, q]), int(var[i, q])))
                for i, q in zip(i_idx, k_idx, strict=True)
            ]
        # Mỗi bài nới lỏng đã giải đều cho một cận trên hợp lệ, kể cả khi dừng sớm.
        bound = constant - float(result.fun)
        done = not violated
        if done or time.perf_counter() - start > time_limit:
            return bound, done, rounds
        violated.sort(key=lambda item: -item[0])
        for _, triple in violated[:CUTS_PER_ROUND]:
            cuts[triple] = None


def main() -> None:
    graphs = {
        "karate": nx.karate_club_graph(),
        "les_miserables": nx.les_miserables_graph(),
        "florentine": nx.florentine_families_graph(),
        "davis_southern_women": nx.davis_southern_women_graph(),
    }
    rows = []
    for name, h in graphs.items():
        index = {v: i for i, v in enumerate(h.nodes)}
        g = WeightedGraph.from_edges(len(index), [(index[u], index[v]) for u, v in h.edges])
        start = time.perf_counter()
        lb = max(algo(g, seed=s).modularity for algo in (louvain, leiden) for s in range(20))
        ub, closed, rounds = upper_bound(g)
        seconds = time.perf_counter() - start
        gap = max(0.0, ub - lb) / max(1e-9, abs(lb))
        row = {
            "graph": name,
            "n": g.n,
            "m": g.m,
            "lb": lb,
            "ub": ub,
            "gap": gap,
            "certified_optimal": bool(ub - lb < 1e-6),
            "all_cuts_satisfied": closed,
            "rounds": rounds,
            "seconds": seconds,
        }
        rows.append(row)
        print(
            f"{name:22s} n={g.n:3d} m={g.m:4d}  LB={lb:.5f}  UB={ub:.5f}  "
            f"gap={gap:.2%}  {seconds:.1f}s",
            flush=True,
        )
    stop = "hết vi phạm hoặc 600 s"
    save("modularity_bounds", {"machine": machine(), "stop": stop, "rows": rows})


if __name__ == "__main__":
    main()
