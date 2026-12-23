"""Link prediction on undirected graphs: neighbourhood scores and their evaluation."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from snainsight.graph import Graph

Pair = tuple[int, int]
FloatArray = npt.NDArray[np.float64]


@dataclass(frozen=True)
class Scores:
    common: int
    jaccard: float
    adamic_adar: float


def score_pairs(g: Graph) -> dict[Pair, Scores]:
    """Scores for every non-adjacent pair (u < v) at distance 2.

    All other non-adjacent pairs have no common neighbour and score 0. Each vertex w is visited
    as the middle of deg(w)^2 / 2 pairs, so the total time is O(sum_w deg(w)^2).
    """
    if g.directed:
        raise ValueError("link prediction supports undirected graphs only")
    degree = [int(d) for d in g.degree()]
    neighbours = [set(g.neighbors(v).tolist()) for v in range(g.n)]
    common: dict[Pair, int] = {}
    adamic: dict[Pair, float] = {}
    for w in range(g.n):
        middle = g.neighbors(w).tolist()  # sorted, so u < v below
        for i, u in enumerate(middle):
            for v in middle[i + 1 :]:
                if v in neighbours[u]:
                    continue
                common[u, v] = common.get((u, v), 0) + 1
                # w is adjacent to both u and v, so deg(w) >= 2 and log(deg(w)) > 0.
                adamic[u, v] = adamic.get((u, v), 0.0) + 1.0 / math.log(degree[w])
    return {
        (u, v): Scores(c, c / (degree[u] + degree[v] - c), adamic[u, v])
        for (u, v), c in common.items()
    }


def score_from(g: Graph, source: int) -> dict[int, Scores]:
    """``score_pairs`` restricted to pairs containing ``source``, keyed by the other vertex.

    Only walks of length 2 from ``source`` are visited: O(sum of deg(w) over its neighbours).
    """
    if g.directed:
        raise ValueError("link prediction supports undirected graphs only")
    if not 0 <= source < g.n:
        raise ValueError(f"source {source} is outside 0..{g.n - 1}")
    degree = g.degree()
    near = set(g.neighbors(source).tolist())
    common: dict[int, int] = {}
    adamic: dict[int, float] = {}
    for w in sorted(near):
        for v in g.neighbors(w).tolist():
            if v == source or v in near:
                continue
            common[v] = common.get(v, 0) + 1
            adamic[v] = adamic.get(v, 0.0) + 1.0 / math.log(int(degree[w]))
    return {
        v: Scores(c, c / (len(near) + int(degree[v]) - c), adamic[v]) for v, c in common.items()
    }


def auc(positive: Sequence[float], negative: Sequence[float]) -> float:
    """Probability that a random positive outscores a random negative (ties count half)."""
    if not positive or not negative:
        raise ValueError("need at least one positive and one negative score")
    ordered = np.sort(np.asarray(negative, dtype=np.float64))
    values = np.asarray(positive, dtype=np.float64)
    below = np.searchsorted(ordered, values, side="left")
    not_above = np.searchsorted(ordered, values, side="right")
    return float((below + not_above).sum() / (2.0 * len(ordered) * len(values)))


def precision_at_k(ranked: Sequence[Pair], relevant: set[Pair], k: int) -> float:
    """Share of the first k ranked pairs that are relevant (missing positions count as misses)."""
    if k <= 0:
        raise ValueError("k must be positive")
    return sum(pair in relevant for pair in ranked[:k]) / k


def split_by_time(
    edges: Sequence[tuple[int, int, float]], train_fraction: float = 0.8
) -> tuple[list[Pair], list[Pair]]:
    """Old edges for training, later new edges for testing. Pairs are returned with u < v.

    The cut is at the timestamp of the train_fraction-th edge; edges sharing that timestamp stay
    in training, so no test edge is as old as a training edge.
    """
    if not 0.0 < train_fraction < 1.0:
        raise ValueError("train_fraction must be in (0, 1)")
    if not edges:
        return [], []
    times = sorted(t for _, _, t in edges)
    cutoff = times[max(math.ceil(train_fraction * len(times)) - 1, 0)]
    train = {(min(u, v), max(u, v)) for u, v, t in edges if t <= cutoff and u != v}
    later = {(min(u, v), max(u, v)) for u, v, t in edges if t > cutoff and u != v}
    return sorted(train), sorted(later - train)


def evaluate(
    n: int,
    edges: Sequence[tuple[int, int, float]],
    train_fraction: float = 0.8,
    k: int = 10,
    negatives: int = 10_000,
    seed: int = 0,
) -> dict[str, dict[str, float]]:
    """AUC and precision@k of each score on a temporal split.

    AUC compares all test edges with ``negatives`` randomly sampled pairs that never appear.
    """
    train, test = split_by_time(edges, train_fraction)
    positives = set(test)
    if not positives:
        raise ValueError("the split leaves no new edges to predict")
    seen = set(train) | positives
    available = n * (n - 1) // 2 - len(seen)
    if available <= 0:
        raise ValueError("there is no absent pair to use as a negative")
    rng = np.random.default_rng(seed)
    sampled: list[Pair] = []
    while len(sampled) < negatives:
        a, b = (int(x) for x in rng.integers(0, n, size=2))
        pair = (min(a, b), max(a, b))
        if a != b and pair not in seen:
            sampled.append(pair)

    scores = score_pairs(Graph.from_edges(n, train))
    zero = Scores(0, 0.0, 0.0)
    result: dict[str, dict[str, float]] = {}
    for name in ("common", "jaccard", "adamic_adar"):
        value = {pair: float(getattr(s, name)) for pair, s in scores.items()}
        ranked = sorted(value, key=lambda pair: (-value[pair], pair))
        result[name] = {
            "auc": auc(
                [value.get(p, float(getattr(zero, name))) for p in test],
                [value.get(p, float(getattr(zero, name))) for p in sampled],
            ),
            "precision_at_k": precision_at_k(ranked, positives, k),
        }
    return result
