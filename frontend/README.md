# Frontend

React + Cytoscape.js dashboard (task B6). The JSON contract is in `../docs/api.md`.

```bash
pip install -e ".[dev]"
npm --prefix frontend install
npm --prefix frontend run build
uvicorn snainsight.api.main:app   # http://127.0.0.1:8000
```

The API also serves `frontend/dist`. For development run `npm --prefix frontend run dev`; Vite proxies `/api` to port 8000.
Test file: `public/demo.csv`.
