"""Phần B chạy trực tiếp trên `Graph` của A2."""

from snainsight import Graph
from snainsight.community import leiden, louvain
from snainsight.components import bridges_and_articulation_points, strongly_connected_components
from snainsight.paths import shortest_path, walk_counts
from snainsight.weighted import WeightedGraph

EDGES = [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 5), (5, 3)]


def test_core_graph_works_with_part_b() -> None:
    g = Graph.from_edges(6, EDGES)
    assert len(strongly_connected_components(g)) == 1
    assert bridges_and_articulation_points(g) == ([(2, 3)], [2, 3])
    assert shortest_path(g, 0, 4) == [0, 2, 3, 4]
    assert walk_counts(g, 0, 2)[0] == 2
    for algorithm in (louvain, leiden):
        assert algorithm(g).communities == [[0, 1, 2], [3, 4, 5]]


def test_from_graph_keeps_structure() -> None:
    w = WeightedGraph.from_graph(Graph.from_edges(6, EDGES, directed=True))
    assert w.directed and w.n == 6 and w.m == 7
    assert w.labels[5] == "5"
