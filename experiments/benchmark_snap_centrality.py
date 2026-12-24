"""N2 and N3: centrality on SNAP com-Amazon and com-DBLP (about 10^6 edges).

Data: the files listed in benchmark_snap.py, in data/raw/snap/ (not committed).

Exact closeness and betweenness cost O(n m): hours per graph on a laptop. So the full graph is
measured with the sampled versions, and their error is measured against exact values on a
connected subnetwork (the BFS ball around the highest-degree vertex), as N3 allows.

    python experiments/benchmark_snap_centrality.py amazon
    python experiments/benchmark_snap_centrality.py dblp
"""

from __future__ import annotations

import argparse
import math
import os
import statistics
import time
from collections.abc import Callable
from typing import Any

import igraph as ig
import numpy as np
from _common import machine, save
from benchmark_snap import load

from snainsight.centrality import (
    betweenness_from_sources,
    betweenness_sampled,
    closeness_centrality,
    closeness_sampled,
    degree_centrality,
)
from snainsight.components import bridges_and_articulation_points
from snainsight.graph import Graph
from snainsight.pagerank import pagerank
from snainsight.traversal import bfs_distances
from snainsight.weighted import WeightedGraph

THREADS = min(8, os.cpu_count() or 1)
PIVOTS = 256
SUBGRAPH = 30_000
SAMPLES = (64, 256, 1024, 4096)
SEEDS = 10
DELTA = 0.1


def timed(run: Callable[[], Any], repeats: int) -> tuple[dict[str, float], Any]:
    """Median and interquartile range of ``repeats`` runs, and the last result."""
    seconds = []
    for _ in range(repeats):
        start = time.perf_counter()
        result = run()
        seconds.append(time.perf_counter() - start)
    quartiles = statistics.quantiles(seconds, n=4) if repeats > 1 else [seconds[0]] * 3
    stats = {
        "median_s": statistics.median(seconds),
        "iqr_s": quartiles[2] - quartiles[0],
        "repeats": repeats,
    }
    return stats, result


def build(n: int, src: np.ndarray, dst: np.ndarray) -> Graph:
    weighted = WeightedGraph.from_arrays(n, src, dst, np.ones(len(src)), False, [""] * n)
    return Graph(n, weighted.indptr, weighted.indices, False)


def ball(g: Graph, size: int) -> Graph:
    """Induced subgraph on the ``size`` vertices closest to the highest-degree vertex."""
    dist = bfs_distances(g, int(np.argmax(g.degree())))
    reached = np.flatnonzero(dist >= 0)
    keep = reached[np.argsort(dist[reached], kind="stable")][:size]
    new_id = np.full(g.n, -1)
    new_id[keep] = np.arange(len(keep))
    src = new_id[np.repeat(np.arange(g.n), g.degree())]
    dst = new_id[g.indices]
    inside = (src >= 0) & (dst >= 0) & (src < dst)
    return build(len(keep), src[inside], dst[inside])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=["amazon", "dblp"])
    name = parser.parse_args().name

    n, src, dst, _, _ = load(name)
    g = build(n, src, dst)
    print(f"{name}: n={g.n:,} m={g.m:,}, {THREADS} threads", flush=True)

    tiny = Graph.from_edges(4, [(0, 1), (1, 2), (2, 3)])
    closeness_sampled(tiny, 4), betweenness_sampled(tiny, 4)  # compile the kernels first
    closeness_centrality(tiny)

    result: dict[str, Any] = {
        "machine": machine(),
        "graph": {"name": f"com-{name}", "n": g.n, "m": g.m},
        "threads": THREADS,
        "full": {},
    }
    full = result["full"]

    def record(key: str, stats: dict[str, float], **extra: Any) -> None:
        full[key] = {**stats, **extra}
        print(f"  {key}: {stats['median_s']:.3f}s {extra}", flush=True)
        save(f"benchmark_snap_centrality_{name}", result)

    stats, _ = timed(lambda: degree_centrality(g), 5)
    record("degree", stats)

    stats, ours = timed(lambda: pagerank(g), 5)
    record("pagerank", stats)
    other = ig.Graph(g.n, np.stack([src, dst], axis=1).tolist())
    stats, reference = timed(lambda: other.pagerank(damping=0.85), 5)
    record("pagerank_igraph", stats, max_abs_diff=float(np.abs(ours - reference).max()))

    stats, (bridges, cuts) = timed(lambda: bridges_and_articulation_points(g), 1)
    record("bridges", stats, bridges=len(bridges), articulation_points=len(cuts))

    for key, function in (("closeness", closeness_sampled), ("betweenness", betweenness_sampled)):
        stats, _ = timed(lambda f=function: f(g, PIVOTS, seed=1, threads=THREADS), 3)
        record(
            f"{key}_sampled",
            stats,
            k=PIVOTS,
            exact_extrapolated_s=stats["median_s"] * g.n / PIVOTS,
        )

    part = ball(g, SUBGRAPH)
    print(f"  subnetwork: n={part.n:,} m={part.m:,}", flush=True)
    close_stats, close_exact = timed(lambda: closeness_centrality(part, threads=THREADS), 1)
    print(f"  exact closeness on subnetwork: {close_stats['median_s']:.1f}s", flush=True)
    between_stats, between_exact = timed(
        lambda: betweenness_from_sources(part, np.arange(part.n), threads=THREADS), 1
    )
    print(f"  exact betweenness on subnetwork: {between_stats['median_s']:.1f}s", flush=True)

    rows = []
    for k in SAMPLES:
        between_errors, close_errors, seconds = [], [], []
        for seed in range(SEEDS):
            start = time.perf_counter()
            estimate = betweenness_sampled(part, k, seed=seed, threads=THREADS)
            seconds.append(time.perf_counter() - start)
            between_errors.append(float(np.abs(estimate - between_exact).max()))
            close = closeness_sampled(part, k, seed=seed, threads=THREADS)
            close_errors.append(float(np.abs(close - close_exact).max()))
        eps = math.sqrt((part.n / (part.n - 1)) ** 2 * math.log(2 * part.n / DELTA) / (2 * k))
        rows.append(
            {
                "k": k,
                "betweenness_error_median": statistics.median(between_errors),
                "betweenness_error_worst": max(between_errors),
                "hoeffding_eps": eps,
                "closeness_error_median": statistics.median(close_errors),
                "closeness_error_worst": max(close_errors),
                "betweenness_median_s": statistics.median(seconds),
            }
        )
        print(f"  {rows[-1]}", flush=True)
        result["subnetwork"] = {
            "n": part.n,
            "m": part.m,
            "exact_closeness_s": close_stats["median_s"],
            "exact_betweenness_s": between_stats["median_s"],
            "max_betweenness": float(between_exact.max()),
            "max_closeness": float(close_exact.max()),
            "rows": rows,
        }
        save(f"benchmark_snap_centrality_{name}", result)


if __name__ == "__main__":
    main()
