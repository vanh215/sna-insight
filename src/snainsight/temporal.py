"""B5. Cộng đồng theo thời gian (F7).

Mỗi lát thời gian chạy Leiden riêng, sau đó ghép cộng đồng của hai lát liền kề
theo chỉ số Jaccard >= threshold trên tập đỉnh.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .community import leiden
from .weighted import WeightedGraph


@dataclass
class Community:
    id: int  # mã bền vững xuyên các lát, dùng để giữ màu trên giao diện
    members: frozenset[int]


@dataclass
class Slice:
    start: int
    end: int  # bao gồm
    communities: list[Community]
    modularity: float


@dataclass
class Event:
    kind: str  # birth | continue | split | merge | death
    start: int  # mốc bắt đầu của lát mới (với death: lát mà cộng đồng vắng mặt)
    sources: list[int]
    targets: list[int]


def jaccard(a: frozenset[int], b: frozenset[int]) -> float:
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def _detect(edges: list[tuple[int, int, float]], seed: int) -> tuple[list[frozenset[int]], float]:
    nodes = sorted({x for u, v, _ in edges for x in (u, v)})
    local = {v: i for i, v in enumerate(nodes)}
    g = WeightedGraph.from_edges(len(nodes), ((local[u], local[v], w) for u, v, w in edges))
    result = leiden(g, seed=seed)
    return [frozenset(nodes[i] for i in group) for group in result.communities], result.modularity


def temporal_communities(
    edges: Sequence[tuple[int, int, float, int | None]],
    window: int = 1,
    threshold: float = 0.3,
    seed: int = 0,
) -> tuple[list[Slice], list[Event]]:
    """Cắt [t_min, t_max] thành các đoạn rời nhau dài `window`; bỏ đoạn không có cạnh."""
    if window < 1:
        raise ValueError("window phải >= 1")
    if not 0 < threshold <= 1:
        raise ValueError("threshold phải trong (0, 1]")
    buckets: dict[int, list[tuple[int, int, float]]] = {}
    times = [t for *_, t in edges if t is not None]
    if len(times) != len(edges):
        raise ValueError("mọi cạnh phải có mốc thời gian")
    if not times:
        return [], []
    first = min(times)
    for u, v, w, t in edges:
        assert t is not None
        buckets.setdefault((t - first) // window, []).append((u, v, w))

    slices: list[Slice] = []
    events: list[Event] = []
    next_id = 0
    previous: list[Community] = []
    for index in sorted(buckets):
        start = first + index * window
        groups, q = _detect(buckets[index], seed)
        preds = [
            [p for p, old in enumerate(previous) if jaccard(old.members, c) >= threshold]
            for c in groups
        ]
        succs = [[i for i, ps in enumerate(preds) if p in ps] for p in range(len(previous))]

        # Kế thừa mã khi hai bên là lựa chọn tốt nhất của nhau (ghép 1-1).
        inherited: dict[int, int] = {}
        pairs = sorted(
            (
                (jaccard(previous[p].members, groups[i]), p, i)
                for i, ps in enumerate(preds)
                for p in ps
            ),
            key=lambda x: (-x[0], x[1], x[2]),
        )
        used: set[int] = set()
        for _, p, i in pairs:
            if i not in inherited and p not in used:
                inherited[i] = previous[p].id
                used.add(p)

        current: list[Community] = []
        for i, members in enumerate(groups):
            if i in inherited:
                current.append(Community(inherited[i], members))
            else:
                current.append(Community(next_id, members))
                next_id += 1

        for i, ps in enumerate(preds):
            if not ps:
                events.append(Event("birth", start, [], [current[i].id]))
            elif len(ps) >= 2:
                events.append(Event("merge", start, [previous[p].id for p in ps], [current[i].id]))
            elif len(succs[ps[0]]) == 1:
                events.append(Event("continue", start, [previous[ps[0]].id], [current[i].id]))
        for p, targets in enumerate(succs):
            if not targets:
                events.append(Event("death", start, [previous[p].id], []))
            elif len(targets) >= 2:
                events.append(
                    Event("split", start, [previous[p].id], [current[i].id for i in targets])
                )

        slices.append(Slice(start, start + window - 1, current, q))
        previous = current
    return slices, events
