# Experiments

One script per experiment, each runnable with a single command and a fixed random seed. Every number in the report must come from a script here (course rule 1.8).

Benchmark protocol (R8): repeat enough runs, report median and interquartile range, record machine configuration, and keep before/after timings for each optimisation.

| Script | Task | Output in `results/` |
|---|---|---|
| `resolution_limit.py` | B4 | `resolution_limit.json` |
| `disconnected_louvain.py` | B3 | `disconnected_louvain.json` |
| `benchmark_community.py` | N2, R8 | `benchmark_community_<m>.json` (`_before` = before optimising `_renumber`) |
| `coauthor_vn.py` | B7 | `coauthor_vn.json` (aggregates only; downloads go to `data/raw/`) |
| `benchmark_snap.py amazon\|dblp` | N2 | `benchmark_snap_<name>.json` |
| `modularity_bounds.py` | M4 | `modularity_bounds.json` |
| `benchmark_centrality.py` | A3, N2, N3, R8 | `benchmark_centrality.json` (python = before, numba = after) |
| `karate_check.py` | N1 | `karate_check.json` |
| `mutation_pagerank.py` | R3 | `mutation_pagerank.json` |
| `linkpred_coauthor.py` | N4 | `linkpred_coauthor.json` (needs `coauthor_vn.py` first) |
| `benchmark_snap_centrality.py amazon\|dblp` | N2, N3 | `benchmark_snap_centrality_<name>.json` |

Run them all again with `python experiments/run_all.py`.
