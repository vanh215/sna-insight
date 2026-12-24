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
| 2026-12 | Dương | Claude Code | Draft weighted CSR graph, CSV/GraphML import, OpenAlex fetch and tests (task B1) | `io.py`, `openalex.py`, `weighted.py`, `csr.py` and their tests |
| 2026-12 | Dương | Claude Code | Draft Tarjan, shortest paths, walk counts and tests (task B2) | `components.py`, `paths.py` and their tests |
| 2026-12 | Dương | Claude Code | Draft Louvain, Leiden, benchmarks and experiments (tasks B3, B4) | `community/`, `experiments/` |
| 2026-12 | Dương | Claude Code | Draft temporal communities and tests (task B5) | `temporal.py`, `tests/test_temporal.py` |
| 2026-12 | Dương | Claude Code | Draft web dashboard, temporary dev server and API proposal (task B6) | `frontend/`, `docs/api.md` |
| 2026-12 | Dương | Claude Code | Draft co-authorship analysis and report chapter with proofs (tasks B4, B7) | `experiments/coauthor_vn.py`, `report/bao-cao-duong.md` |
| 2026-12 | Dương | Claude Code | SNAP benchmarks, modularity upper bound, brute-force cross-check (N2, M4, R3) | `experiments/benchmark_snap.py`, `experiments/modularity_bounds.py`, `tests/test_modularity_exact.py`, report sections 4.1 and 7.3 |
| 2026-12 | Trưởng nhóm | Claude Code | API FastAPI và test (A7) | `src/snainsight/api/`, `tests/test_api.py`, `score_from` trong `linkpred.py` |
| 2026-12 | Dương | Claude Code | Time-split link prediction on the co-authorship network and its write-up (N4) | `experiments/linkpred_coauthor.py`, report section 8.1 |
| 2026-12 | Trưởng nhóm | Claude Code | Kernel Numba cho độ trung gian và độ gần, xấp xỉ lấy mẫu, chứng minh chặn sai số, đo thời gian (A3) | `src/snainsight/centrality*.py`, `docs/proofs/brandes.md`, `experiments/benchmark_centrality.py` |
| 2026-12 | Trưởng nhóm | Claude Code | Soạn và ghép báo cáo, kiểm thử đột biến PageRank, đối chiếu karate | báo cáo (mọi chương), `experiments/karate_check.py`, `experiments/mutation_pagerank.py` |
| 2026-12 | Trưởng nhóm | Claude Code | Đo chỉ số trung tâm trên SNAP (N2, N3): BFS nhiều luồng, độ gần lấy mẫu và chứng minh chặn sai số | `centrality*.py`, `experiments/benchmark_snap_centrality.py`, `docs/proofs/brandes.md` |
| 2026-12 | Trưởng nhóm | Claude Code | Phân bố, so sánh thứ hạng (F2), đóng gói và triển khai web, slide, video demo | `frontend/`, `Dockerfile`, `render.yaml`, `run.py`, `README.md`, hồ sơ nộp |
