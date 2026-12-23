import networkx as nx
from hypothesis import strategies as st

from snainsight.weighted import WeightedGraph as Graph


@st.composite
def graphs(draw, directed=False, max_n=12, max_edges=30):
    n = draw(st.integers(1, max_n))
    vertex = st.integers(0, n - 1)
    edges = draw(st.lists(st.tuples(vertex, vertex), max_size=max_edges))
    return Graph.from_edges(n, edges, directed)


def to_nx(g: Graph):
    h = nx.DiGraph() if g.directed else nx.Graph()
    h.add_nodes_from(range(g.n))
    h.add_weighted_edges_from(g.edges())
    return h
