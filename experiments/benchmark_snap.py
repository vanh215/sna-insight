"""N2: Louvain và Leiden trên SNAP com-Amazon, com-DBLP; so với igraph và leidenalg.

Tải về data/raw/snap/ (không commit) từ https://snap.stanford.edu/data/bigdata/communities/:
com-{amazon,dblp}.ungraph.txt.gz và com-{amazon,dblp}.top5000.cmty.txt.gz

NMI: cộng đồng thật của SNAP chồng lấn và không phủ hết đỉnh, nên chỉ tính trên các
đỉnh thuộc ĐÚNG MỘT cộng đồng trong danh sách top 5000.

    python experiments/benchmark_snap.py amazon
    python experiments/benchmark_snap.py dblp
"""

from __future__ import annotations

import argparse
import gzip
import time
from collections.abc import Callable

import igraph as ig
import leidenalg
import numpy as np
from _common import ROOT, machine, save
from benchmark_community import measure, nmi

from snainsight.community import leiden, louvain, modularity
from snainsight.weighted import WeightedGraph

DATA = ROOT / "data" / "raw" / "snap"


def load(name: str) -> tuple[int, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Trả về (n, src, dst, đỉnh có nhãn, nhãn thật của các đỉnh đó)."""
    edges = np.loadtxt(DATA / f"com-{name}.ungraph.txt.gz", dtype=np.int64)
    ids, dense = np.unique(edges, return_inverse=True)
    dense = dense.reshape(edges.shape)
    with gzip.open(DATA / f"com-{name}.top5000.cmty.txt.gz", "rt") as f:
        groups = [np.array(line.split(), dtype=np.int64) for line in f if line.strip()]
    members = np.concatenate(groups)
    labels = np.repeat(np.arange(len(groups)), [len(g) for g in groups])
    nodes, first, count = np.unique(members, return_index=True, return_counts=True)
    once = nodes[count == 1]
    return len(ids), dense[:, 0], dense[:, 1], np.searchsorted(ids, once), labels[first[count == 1]]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=["amazon", "dblp"])
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()

    n, src, dst, scored, truth = load(args.name)
    g = WeightedGraph.from_arrays(n, src, dst, np.ones(len(src)), False, [""] * n)
    print(f"{args.name}: n={n:,}  m={g.m:,}  đỉnh dùng tính NMI={len(scored):,}", flush=True)

    warm = WeightedGraph.from_edges(4, [(0, 1), (1, 2), (2, 3)])
    start = time.perf_counter()
    louvain(warm, engine="numba")
    leiden(warm, engine="numba")
    jit_seconds = time.perf_counter() - start

    other = ig.Graph(n, np.stack([src, dst], axis=1).tolist())

    def reference(iterations: int) -> Callable[[int], list[int]]:
        return lambda k: (
            leidenalg.find_partition(
                other, leidenalg.ModularityVertexPartition, seed=k, n_iterations=iterations
            ).membership
        )

    r = args.repeats
    cases: list[tuple[str, Callable[[int], list[int]], int]] = [
        ("louvain numba", lambda k: louvain(g, seed=k, engine="numba").membership, r),
        ("leiden numba", lambda k: leiden(g, seed=k, engine="numba").membership, r),
        ("igraph louvain", lambda k: other.community_multilevel().membership, r),
        ("leidenalg 1 vong", reference(1), r),
        ("leidenalg 2 vong", reference(2), r),
        ("louvain python", lambda k: louvain(g, seed=k, engine="python").membership, 1),
        ("leiden python", lambda k: leiden(g, seed=k, engine="python").membership, 1),
    ]
    rows = []
    for name, run, repeats in cases:
        stats, membership = measure(run, repeats)
        labels = np.asarray(membership)
        row = {
            "name": name,
            **stats,
            "modularity": modularity(g, membership),
            "nmi": nmi(truth, labels[scored]),
            "communities": len(set(membership)),
        }
        rows.append(row)
        print(
            f"{name:17s} {row['median_s']:8.2f}s (IQR {row['iqr_s']:.2f}, {repeats} lần)  "
            f"Q={row['modularity']:.4f}  NMI={row['nmi']:.4f}  cđ={row['communities']}",
            flush=True,
        )
        save(
            f"benchmark_snap_{args.name}",
            {
                "machine": machine(),
                "graph": {"name": f"com-{args.name}", "n": n, "m": g.m, "nmi_nodes": len(scored)},
                "jit_compile_s": jit_seconds,
                "rows": rows,
            },
        )


if __name__ == "__main__":
    main()
