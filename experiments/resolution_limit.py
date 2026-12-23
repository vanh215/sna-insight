"""T4/M7: giới hạn phân giải trên vòng gồm r clique K_s (Fortunato-Barthelemy 2007).

Lý thuyết: gộp từng cặp clique kề nhau cho Q lớn hơn để riêng khi r > s(s-1)+2.
"""

from __future__ import annotations

from _common import save

from snainsight.community import leiden, louvain, modularity
from snainsight.weighted import WeightedGraph as Graph

S = 5


def ring_of_cliques(r: int, s: int) -> Graph:
    edges = []
    for c in range(r):
        base = c * s
        edges += [(base + i, base + j) for i in range(s) for j in range(i + 1, s)]
        edges.append((base, ((c + 1) % r) * s + 1))
    return Graph.from_edges(r * s, edges)


def main() -> None:
    rows = []
    print(f"s={S}, ngưỡng lý thuyết r* = {S * (S - 1) + 2}")
    print("   r  Q(riêng)  Q(cặp)   Leiden: số cđ, Q     Louvain: số cđ   gamma=2: số cđ")
    for r in (10, 16, 20, 22, 24, 30, 40, 60, 100):
        g = ring_of_cliques(r, S)
        single = modularity(g, [v // S for v in range(g.n)])
        paired = modularity(g, [v // (2 * S) for v in range(g.n)])
        best = max((leiden(g, seed=k) for k in range(10)), key=lambda x: x.modularity)
        lv = max((louvain(g, seed=k) for k in range(10)), key=lambda x: x.modularity)
        high = max((leiden(g, gamma=2.0, seed=k) for k in range(10)), key=lambda x: x.modularity)
        rows.append(
            {
                "r": r,
                "q_single": single,
                "q_paired": paired,
                "leiden_count": len(best.communities),
                "leiden_q": best.modularity,
                "louvain_count": len(lv.communities),
                "leiden_gamma2_count": len(high.communities),
            }
        )
        print(
            f"{r:4d}  {single:.4f}    {paired:.4f}   "
            f"{len(best.communities):4d}, {best.modularity:.4f}"
            f"  {len(lv.communities):4d}  {len(high.communities):4d}"
        )
    save("resolution_limit", {"clique_size": S, "threshold": S * (S - 1) + 2, "rows": rows})


if __name__ == "__main__":
    main()
