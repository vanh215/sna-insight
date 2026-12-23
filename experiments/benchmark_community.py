"""N2/R8: đo Louvain và Leiden trên đồ thị tổng hợp cỡ 10^6 cạnh.

Đồ thị phân hoạch cài sẵn (planted partition), seed cố định, nên có nhãn thật để
tính NMI. So với igraph (Louvain) và leidenalg (Leiden).

    python experiments/benchmark_community.py              # đầy đủ
    python experiments/benchmark_community.py --edges 1e5  # chạy nhanh
    python experiments/benchmark_community.py --profile    # cProfile bản Numba
"""

from __future__ import annotations

import argparse
import cProfile
import pstats
import statistics
import time
from collections.abc import Callable

import igraph as ig
import leidenalg
import numpy as np
from _common import machine, save

from snainsight.community import leiden, louvain, modularity
from snainsight.weighted import WeightedGraph as Graph


def planted(
    n_edges: int, size: int, mixing: float, seed: int
) -> tuple[int, np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    n = n_edges // 5
    n -= n % size
    truth = np.arange(n) // size
    src = rng.integers(0, n, n_edges)
    inside = (src // size) * size + rng.integers(0, size, n_edges)
    dst = np.where(rng.random(n_edges) < mixing, rng.integers(0, n, n_edges), inside)
    keep = src != dst
    pairs = np.unique(np.sort(np.stack([src[keep], dst[keep]], axis=1), axis=1), axis=0)
    return n, pairs[:, 0], pairs[:, 1], truth


def nmi(a: np.ndarray, b: np.ndarray) -> float:
    """Thông tin tương hỗ chuẩn hóa theo trung bình cộng hai entropy."""
    n = len(a)
    _, a = np.unique(a, return_inverse=True)
    _, b = np.unique(b, return_inverse=True)
    pa, pb = np.bincount(a) / n, np.bincount(b) / n
    joint_key, counts = np.unique(a * len(pb) + b, return_counts=True)
    p = counts / n
    info = np.sum(p * np.log(p / (pa[joint_key // len(pb)] * pb[joint_key % len(pb)])))
    entropy = -(np.sum(pa * np.log(pa)) + np.sum(pb * np.log(pb))) / 2
    return float(info / entropy) if entropy else 1.0


def measure(run: Callable[[int], list[int]], repeats: int) -> tuple[dict[str, float], list[int]]:
    times, membership = [], []
    for k in range(repeats):
        start = time.perf_counter()
        membership = run(k)
        times.append(time.perf_counter() - start)
    q1, _, q3 = statistics.quantiles(times, n=4) if len(times) > 1 else (times[0],) * 3
    return {"median_s": statistics.median(times), "iqr_s": q3 - q1, "runs": repeats}, membership


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--edges", type=float, default=1e6)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--python-repeats", type=int, default=1, help="0 để bỏ bản Python thuần")
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()

    n, src, dst, truth = planted(int(args.edges), size=50, mixing=0.2, seed=1)
    g = Graph.from_arrays(n, src, dst, np.ones(len(src)), False, [""] * n)
    print(f"n={n:,}  m={len(src):,}")

    # Biên dịch Numba trước, để không tính thời gian JIT vào phép đo.
    warm = Graph.from_edges(4, [(0, 1), (1, 2), (2, 3)])
    start = time.perf_counter()
    louvain(warm, engine="numba")
    leiden(warm, engine="numba")
    jit_seconds = time.perf_counter() - start

    if args.profile:
        profiler = cProfile.Profile()
        profiler.runcall(leiden, g, engine="numba")
        pstats.Stats(profiler).sort_stats("tottime").print_stats(8)
        return

    igraph_graph = ig.Graph(n, np.stack([src, dst], axis=1).tolist())
    cases: list[tuple[str, Callable[[int], list[int]], int]] = [
        ("louvain numba", lambda k: louvain(g, seed=k, engine="numba").membership, args.repeats),
        ("leiden numba", lambda k: leiden(g, seed=k, engine="numba").membership, args.repeats),
        ("igraph louvain", lambda k: igraph_graph.community_multilevel().membership, args.repeats),
        (
            "leidenalg",
            lambda k: (
                leidenalg.find_partition(
                    igraph_graph, leidenalg.ModularityVertexPartition, seed=k
                ).membership
            ),
            args.repeats,
        ),
        (
            "louvain python",
            lambda k: louvain(g, seed=k, engine="python").membership,
            args.python_repeats,
        ),
        (
            "leiden python",
            lambda k: leiden(g, seed=k, engine="python").membership,
            args.python_repeats,
        ),
    ]
    rows = []
    for name, run, repeats in cases:
        if repeats < 1:
            continue
        stats, membership = measure(run, repeats)
        row = {
            "name": name,
            **stats,
            "modularity": modularity(g, membership),
            "nmi": nmi(truth, np.asarray(membership)),
            "communities": len(set(membership)),
        }
        rows.append(row)
        print(
            f"{name:16s} {row['median_s']:8.2f}s (IQR {row['iqr_s']:.2f}, {repeats} lần)  "
            f"Q={row['modularity']:.4f}  NMI={row['nmi']:.4f}  cđ={row['communities']}",
            flush=True,
        )
    save(
        f"benchmark_community_{len(src)}",
        {
            "machine": machine(),
            "graph": {"n": n, "m": len(src), "community_size": 50, "mixing": 0.2, "seed": 1},
            "jit_compile_s": jit_seconds,
            "rows": rows,
        },
    )


if __name__ == "__main__":
    main()
