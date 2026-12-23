# Frontend

React + Cytoscape.js dashboard (task B6). The JSON contract is in `../docs/api.md`.

```bash
pip install -e ".[dev]"
npm --prefix frontend install
npm --prefix frontend run build
python frontend/dev_api.py   # http://127.0.0.1:8000
```

`dev_api.py` is a temporary stand-in until the FastAPI endpoints (A7) exist. Its centrality and
link-prediction values come from NetworkX and must be replaced by the A3, A4 and A6 code.
Test file: `public/demo.csv`.
