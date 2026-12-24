# SNA-Insight

A web dashboard for social network analysis, built for the Discrete Mathematics course at Vietnam Japan University (VNU), topic 21. Upload a network (CSV or GraphML) and it computes centrality, structure, communities, shortest relationship paths and likely future links.

All core algorithms are implemented from scratch. NetworkX, igraph and leidenalg are used only to cross-check results.

**Live demo:** <https://sna-insight.onrender.com> (free hosting: the first visit after an idle period takes about a minute).

## What it does

- **Centrality:** degree, closeness, betweenness (Brandes, exact and sampled), PageRank (power iteration and local push); distribution and rank comparison in the dashboard.
- **Structure:** connected and strongly connected components, bridges, articulation points, shortest paths, k-step walk counts.
- **Communities:** Louvain and Leiden, modularity, communities over time with birth, split, merge and death events.
- **Link prediction:** common neighbours, Jaccard, Adamic–Adar, evaluated with AUC and precision@k on a time split.
- **Formal proof:** in Lean 4, the PageRank update is a contraction with factor α.

Not implemented: node2vec embeddings and anomalous-account detection (listed as optional extensions).

## Run it

One command, from source (Python 3.11+ and Node.js):

```bash
python run.py
```

Or with Docker:

```bash
docker compose up
```

Then open <http://127.0.0.1:8000>. Input format: a CSV whose header is `source,target`, with optional `weight` and `year` columns, or a GraphML file.

## Deploy

[render.yaml](render.yaml) describes a free Render web service built from the [Dockerfile](Dockerfile): in the Render dashboard choose **New → Blueprint** and select this repository. Two environment variables lower the limits on a small server: `SNA_MAX_UPLOAD_MB` and `SNA_MAX_EXACT` (largest graph for exact closeness and betweenness). Uploaded graphs are kept in memory only, at most eight of them, and are lost on restart. There is no authentication, so do not upload sensitive data.

## Develop and test

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
ruff check .
mypy
pytest                              # branch coverage must stay at or above 85%
cd frontend && npm ci && npm test && npm run build
cd ../lean && lake exe cache get && lake build
```

Run every experiment again with `python experiments/run_all.py` (see [experiments/README.md](experiments/README.md); datasets in [data/README.md](data/README.md)).

## Layout

```
src/snainsight/        core library (Python, NumPy, Numba)
src/snainsight/api/    REST service (FastAPI), described in docs/api.md
frontend/              web dashboard (React, Cytoscape.js)
lean/                  Lean 4 proofs
tests/                 unit, reference-comparison and property-based tests
experiments/           benchmarks and evaluations
data/                  dataset sources, licences, access dates
docs/                  proofs, task split, AI usage log
```

## Contributing

Work happens on feature branches and goes into `main` through pull requests reviewed by another member. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT, see [LICENSE](LICENSE).
