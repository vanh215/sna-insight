"""T3: tìm đồ thị mà Louvain trả về cộng đồng không liên thông; so với Leiden."""

from __future__ import annotations

import networkx as nx
from _common import save

from snainsight.community import disconnected_communities, leiden, louvain
from snainsight.weighted import WeightedGraph as Graph

FAMILIES = [
    (
        "planted_partition(20,10,0.25,0.04)",
        300,
        lambda s: nx.planted_partition_graph(20, 10, 0.25, 0.04, seed=s),
    ),
    ("gnm(200,400)", 500, lambda s: nx.gnm_random_graph(200, 400, seed=s)),
    ("gnm(1000,2500)", 300, lambda s: nx.gnm_random_graph(1000, 2500, seed=s)),
    (
        "powerlaw_cluster(2000,3,0.1)",
        100,
        lambda s: nx.powerlaw_cluster_graph(2000, 3, 0.1, seed=s),
    ),
]


def main() -> None:
    summary = []
    for name, trials, make in FAMILIES:
        bad_louvain = bad_leiden = 0
        first = None
        for seed in range(trials):
            h = make(seed)
            g = Graph.from_edges(h.number_of_nodes(), h.edges())
            a = disconnected_communities(g, louvain(g, seed=seed).membership)
            b = disconnected_communities(g, leiden(g, seed=seed).membership)
            bad_louvain += a > 0
            bad_leiden += b > 0
            if a and first is None:
                first = seed
        row = {
            "family": name,
            "trials": trials,
            "louvain_disconnected_runs": bad_louvain,
            "leiden_disconnected_runs": bad_leiden,
            "first_louvain_seed": first,
        }
        print(row)
        summary.append(row)
    save("disconnected_louvain", summary)


if __name__ == "__main__":
    main()
