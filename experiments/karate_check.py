"""N1: our centrality measures against NetworkX on Zachary's karate club.

python experiments/karate_check.py
"""

from __future__ import annotations

import networkx as nx
import numpy as np
from _common import save

from snainsight.centrality import (
    betweenness_centrality,
    closeness_centrality,
    degree_centrality,
)
from snainsight.graph import Graph
from snainsight.pagerank import pagerank


def main() -> None:
    ref = nx.Graph(nx.karate_club_graph().edges())  # unweighted copy
    g = Graph.from_edges(ref.number_of_nodes(), ref.edges())
    pairs = {
        "degree": (degree_centrality(g), nx.degree_centrality(ref)),
        "closeness": (closeness_centrality(g), nx.closeness_centrality(ref)),
        "betweenness": (betweenness_centrality(g), nx.betweenness_centrality(ref)),
        "pagerank": (pagerank(g), nx.pagerank(ref, tol=1e-12, max_iter=1000)),
    }
    rows = []
    for name, (ours, theirs) in pairs.items():
        other = np.array([theirs[v] for v in range(g.n)])
        top = [[int(v), float(ours[v])] for v in np.argsort(-ours, kind="stable")[:5]]
        rows.append(
            {"measure": name, "max_abs_diff": float(np.abs(ours - other).max()), "top5": top}
        )
        print(name, rows[-1]["max_abs_diff"], [v for v, _ in top])
    save("karate_check", {"n": g.n, "m": g.m, "rows": rows})


if __name__ == "__main__":
    main()
