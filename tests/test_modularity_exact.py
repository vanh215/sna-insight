"""R3/M4: đối chứng Louvain và Leiden với vét cạn mọi phân hoạch trên đồ thị nhỏ."""

from collections.abc import Iterator

from hypothesis import given, settings

from snainsight.community import leiden, louvain, modularity
from snainsight.weighted import WeightedGraph
from strategies import graphs


def partitions(n: int) -> Iterator[list[int]]:
    """Mọi phân hoạch của n đỉnh dưới dạng chuỗi tăng trưởng hạn chế (số Bell)."""
    labels = [0] * n

    def extend(i: int, used: int) -> Iterator[list[int]]:
        if i == n:
            yield labels
            return
        for c in range(used + 1):
            labels[i] = c
            yield from extend(i + 1, max(used, c + 1))

    yield from extend(0, 0)


def optimum(g: WeightedGraph) -> float:
    return max(modularity(g, p) for p in partitions(g.n))


def test_partition_count_is_bell_number() -> None:
    assert [sum(1 for _ in partitions(n)) for n in range(1, 7)] == [1, 2, 5, 15, 52, 203]


@settings(max_examples=40, deadline=None)
@given(graphs(max_n=7, max_edges=14))
def test_heuristics_never_exceed_the_exact_optimum(g: WeightedGraph) -> None:
    best = optimum(g)
    for algorithm in (louvain, leiden):
        assert algorithm(g, engine="python").modularity <= best + 1e-9


def test_heuristics_reach_the_optimum_on_two_triangles() -> None:
    g = WeightedGraph.from_edges(6, [(0, 1), (1, 2), (0, 2), (3, 4), (4, 5), (3, 5), (2, 3)])
    best = optimum(g)
    for algorithm in (louvain, leiden):
        assert abs(max(algorithm(g, seed=s).modularity for s in range(5)) - best) < 1e-9
