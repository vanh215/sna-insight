# AI tool usage log

The course requires declaring generative AI use: tool, purpose, affected content. Add one row per use. This table goes into the appendix of the final report.

| Date | Member | Tool | Purpose | Affected content |
|---|---|---|---|---|
| 2026-12 | Trưởng nhóm | Claude Code | Project scaffold (directory layout, CI, config files) | `pyproject.toml`, `.github/`, `src/snainsight/graph.py` starter, `README.md`, `CONTRIBUTING.md` |
| 2026-12 | Trưởng nhóm | Claude Code | Draft BFS and its tests (task A2) | `src/snainsight/traversal.py`, `tests/test_traversal.py` |
| 2026-12 | Trưởng nhóm | Claude Code | Draft degree and closeness centrality and their tests (task A3, part 1) | `src/snainsight/centrality.py`, `tests/test_centrality.py` |
| 2026-12 | Trưởng nhóm | Claude Code | Draft Brandes betweenness and its tests (task A3, part 2) | `src/snainsight/centrality.py`, `tests/test_centrality.py` |
| 2026-12 | Trưởng nhóm | Claude Code | Draft the correctness proof of Brandes' dependency accumulation (T1); member reads, checks and rewrites it | `docs/proofs/brandes.md` |
| 2026-12 | Trưởng nhóm | Claude Code | PageRank và test (A4) | `src/snainsight/pagerank.py`, `tests/test_pagerank.py` |
| 2026-12 | Trưởng nhóm | Claude Code | Dự đoán liên kết và test (A6); chứng minh PageRank (T2) | `src/snainsight/linkpred.py`, `tests/test_linkpred.py`, `docs/proofs/pagerank.md` |
| 2026-12 | Trưởng nhóm | Claude Code | Chứng minh Lean 4: PageRank là ánh xạ co (A5) | `lean/`, job `lean` trong CI |
