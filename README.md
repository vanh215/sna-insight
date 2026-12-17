# SNA-Insight

Social network analysis dashboard built for the Discrete Mathematics course at Vietnam Japan University (VNU). It computes centrality, detects communities, predicts links and flags anomalous accounts on graph data.

> Status: project scaffold. Algorithms are being implemented; see the roadmap below.

## What it does

- Centrality: degree, closeness, betweenness (Brandes, exact and sampled), PageRank (power iteration and push).
- Structure: strongly connected components, bridges, articulation points, shortest paths, k-step walk counts.
- Communities: Louvain and Leiden, modularity, communities over time.
- Link prediction: common neighbours, Jaccard, Adamic–Adar, node2vec, evaluated by AUC and precision@k.
- Security angle: detecting bot or fraud accounts from graph structure.

All core algorithms are implemented from scratch. NetworkX, igraph and leidenalg are used only to cross-check results.

## Architecture

```
src/snainsight/   core library (Python + NumPy + Numba)
src/snainsight/api/   REST service (FastAPI)
frontend/         web dashboard (React + Cytoscape.js)
lean/             Lean 4 formal proofs
tests/            unit, reference-comparison and property-based tests
experiments/      reproducible benchmarks and evaluations
data/             dataset notes (sources, licences, access dates)
docs/             task split, report notes, AI usage log
```

## Quick start

Requires Python 3.11 or newer.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
pytest
uvicorn snainsight.api.main:app --reload
```

Checks that CI runs on every pull request:

```bash
ruff check .
mypy
pytest          # branch coverage must stay at or above 85%
```

## Roadmap

- [x] Repository scaffold, CI, CSR graph structure
- [ ] Centrality: degree, closeness, Brandes
- [ ] PageRank and push algorithm
- [ ] Components, bridges, shortest paths
- [ ] Louvain and Leiden
- [ ] Link prediction and node2vec
- [ ] Temporal communities
- [ ] Web dashboard
- [ ] Lean 4 proof (PageRank is a contraction)
- [ ] Benchmarks against igraph

## Contributing

Work happens on feature branches and goes into `main` through pull requests reviewed by the other member. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT, see [LICENSE](LICENSE).
