"""N2/N3/R8: centrality timings before (pure Python) and after (Numba), and sampling accuracy.

    python experiments/benchmark_centrality.py
    python experiments/benchmark_centrality.py --quick   # small sizes, no file written
"""

from __future__ import annotations

import argparse
import math
import statistics
import time
from collections.abc import Callable
from functools import partial

import igraph as ig
import numpy as np
from _common import machine, save

from snainsight.centrality import (
    betweenness_centrality,
    betweenness_sampled,
    closeness_centrality,
)
from snainsight.graph import Graph
from snainsight.pagerank import pagerank

SEED = 1
DELTA = 0.1


def random_graph(n: int, m: int) -> tuple[Graph, list[tuple[int, int]]]:
    rng = np.random.default_rng(SEED)
    edges = [(int(u), int(v)) for u, v in rng.integers(0, n, size=(m, 2))]
    return Graph.from_edges(n, edges), edges


def timed(run: Callable[[], object], repeats: int) -> dict[str, float]:
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        run()
        times.append(time.perf_counter() - start)
    q1, _, q3 = statistics.quantiles(times, n=4) if repeats > 1 else (times[0],) * 3
    return {"median_s": statistics.median(times), "iqr_s": q3 - q1, "runs": repeats}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    sizes = [200] if args.quick else [500, 1000, 2000]
    repeats = 2 if args.quick else 5
    large_edges = 20_000 if args.quick else 1_000_000

    warm = Graph.from_edges(3, [(0, 1), (1, 2)])
    start = time.perf_counter()
    betweenness_centrality(warm)
    closeness_centrality(warm)
    jit_seconds = time.perf_counter() - start

    exact_rows = []
    for n in sizes:
        g, _ = random_graph(n, 5 * n)
        reference = ig.Graph(n, [(u, int(v)) for u in range(n) for v in g.neighbors(u) if u < v])
        cases: list[tuple[str, Callable[[], object]]] = [
            ("betweenness python", partial(betweenness_centrality, g, engine="python")),
            ("betweenness numba", partial(betweenness_centrality, g, engine="numba")),
            ("betweenness igraph", reference.betweenness),
            ("closeness python", partial(closeness_centrality, g, engine="python")),
            ("closeness numba", partial(closeness_centrality, g, engine="numba")),
        ]
        for name, run in cases:
            row = {"name": name, "n": n, "m": g.m, **timed(run, repeats)}
            exact_rows.append(row)
            print(f"n={n:5d} {name:20s} {row['median_s']:8.3f}s (IQR {row['iqr_s']:.3f})")

    n = sizes[-1]
    g, _ = random_graph(n, 5 * n)
    exact = betweenness_centrality(g)
    accuracy = []
    for k in (64, 256, 1024):
        errors = [np.abs(betweenness_sampled(g, k, seed=s) - exact).max() for s in range(10)]
        row = {
            "n": n,
            "k": k,
            "max_abs_error_median": float(np.median(errors)),
            "max_abs_error_worst": float(max(errors)),
            "hoeffding_eps": n / (n - 1) * math.sqrt(math.log(2 * n / DELTA) / (2 * k)),
            "delta": DELTA,
            "seeds": 10,
            **timed(partial(betweenness_sampled, g, k), repeats),
        }
        accuracy.append(row)
        print(
            f"sampled k={k:5d} worst error {row['max_abs_error_worst']:.5f} "
            f"(bound {row['hoeffding_eps']:.3f}) {row['median_s']:.3f}s"
        )

    start = time.perf_counter()
    big, _ = random_graph(large_edges // 5, large_edges)
    build_seconds = time.perf_counter() - start
    large = {
        "n": big.n,
        "m": big.m,
        "build_s": build_seconds,
        "pagerank": timed(lambda: pagerank(big), repeats),
        "betweenness_sampled_k64": timed(lambda: betweenness_sampled(big, 64), repeats),
    }
    print(
        f"m={big.m:,}: pagerank {large['pagerank']['median_s']:.2f}s, "
        f"betweenness k=64 {large['betweenness_sampled_k64']['median_s']:.2f}s"
    )

    if not args.quick:
        save(
            "benchmark_centrality",
            {
                "machine": machine(),
                "seed": SEED,
                "jit_compile_s": jit_seconds,
                "exact": exact_rows,
                "sampling": accuracy,
                "large": large,
            },
        )


if __name__ == "__main__":
    main()
