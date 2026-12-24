"""REST API of the dashboard (task A7). The JSON contract is described in docs/api.md."""

from __future__ import annotations

import mimetypes
import os
import secrets
import threading
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from snainsight import __version__
from snainsight.centrality import (
    betweenness_centrality,
    closeness_centrality,
    degree_centrality,
)
from snainsight.community import leiden, louvain
from snainsight.components import bridges_and_articulation_points, strongly_connected_components
from snainsight.graph import Graph
from snainsight.io import GraphFormatError, LoadedNetwork, load_bytes
from snainsight.linkpred import score_from
from snainsight.pagerank import pagerank
from snainsight.paths import shortest_path, walk_counts
from snainsight.temporal import temporal_communities


def limit(name: str, default: int) -> int:
    """A positive size limit, overridable by an environment variable on a small server."""
    value = int(os.environ.get(name, default))
    if value < 1:
        raise ValueError(f"{name} must be positive")
    return value


MAX_UPLOAD = limit("SNA_MAX_UPLOAD_MB", 20) * 1024 * 1024
MAX_SHOWN = 1500  # vertices sent to the browser for drawing
# closeness and betweenness are O(n m), skipped above this size
MAX_EXACT = limit("SNA_MAX_EXACT", 5000)
MAX_TIME_POINTS = 100
MAX_WALK_LENGTH = 50
MAX_STORED = 8
TOP_CANDIDATES = 10


@dataclass(frozen=True)
class Stored:
    net: LoadedNetwork
    undirected: Graph  # used by link prediction


_store: dict[str, Stored] = {}
_lock = threading.Lock()
_one_analysis = threading.Lock()  # analyses run one at a time to bound memory use

app = FastAPI(title="SNA-Insight", version=__version__)

# Windows reads MIME types from the registry, which may call .js "text/plain"; browsers then
# refuse to run module scripts and the dashboard stays blank.
mimetypes.add_type("text/javascript", ".js")


def _error(status: int, message: str, line: int | None = None) -> JSONResponse:
    return JSONResponse({"error": message, "line": line}, status_code=status)


@app.exception_handler(GraphFormatError)
def bad_file(_: Request, exc: GraphFormatError) -> JSONResponse:
    return _error(400, str(exc), exc.line)


@app.exception_handler(RequestValidationError)
def bad_parameters(_: Request, exc: RequestValidationError) -> JSONResponse:
    names = ", ".join(str(e["loc"][-1]) for e in exc.errors())
    return _error(400, f"tham số không hợp lệ: {names}")


@app.exception_handler(StarletteHTTPException)
def http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    return _error(exc.status_code, str(exc.detail))


def analyse(net: LoadedNetwork, graph_id: str) -> dict[str, Any]:
    """Everything the dashboard shows. Edge weights are ignored by the centrality measures."""
    g = net.graph
    core = Graph.from_edges(g.n, ((u, v) for u, v, _ in g.edges()), directed=g.directed)

    centrality = {"degree": degree_centrality(core), "pagerank": pagerank(core)}
    if g.n <= MAX_EXACT:
        if not g.directed:
            centrality["closeness"] = closeness_centrality(core)
        centrality["betweenness"] = betweenness_centrality(core)

    degree = core.degree()
    shown = set(sorted(range(g.n), key=lambda v: (-int(degree[v]), v))[:MAX_SHOWN])
    bridges, cuts = bridges_and_articulation_points(g)
    bridge_set = set(bridges)
    partitions = {"leiden": leiden(g), "louvain": louvain(g)}

    temporal = None
    times = {t for *_, t in net.edges if t is not None}
    if net.has_time and len(times) <= MAX_TIME_POINTS:
        slices, events = temporal_communities(net.edges)
        temporal = {
            "slices": [
                {
                    "start": s.start,
                    "end": s.end,
                    "modularity": s.modularity,
                    "communities": [
                        {"id": c.id, "members": sorted(c.members)} for c in s.communities
                    ],
                    "edges": [
                        [u, v]
                        for u, v, _, t in net.edges
                        if t is not None and s.start <= t <= s.end and u in shown and v in shown
                    ],
                }
                for s in slices
            ],
            "events": [asdict(e) for e in events],
        }

    return {
        "id": graph_id,
        "directed": g.directed,
        "n": g.n,
        "m": g.m,
        "labels": g.labels,
        "shown": sorted(shown),
        "edges": [
            {"source": u, "target": v, "weight": w, "bridge": (min(u, v), max(u, v)) in bridge_set}
            for u, v, w in g.edges()
            if u in shown and v in shown
        ],
        "articulation": cuts,
        "bridgeCount": len(bridges),
        "components": len(strongly_connected_components(g)),
        "partitions": {
            name: {"membership": r.membership, "modularity": r.modularity}
            for name, r in partitions.items()
        },
        "centrality": {name: values.tolist() for name, values in centrality.items()},
        "temporal": temporal,
    }


def _ingest(data: bytes, filename: str, directed: bool) -> dict[str, Any]:
    # Random, so that one visitor cannot query another visitor's graph by guessing its id.
    graph_id = secrets.token_urlsafe(12)
    with _one_analysis:
        net = load_bytes(data, filename, directed)
        g = net.graph
        undirected = Graph.from_edges(g.n, ((u, v) for u, v, _ in g.edges()))
        result = analyse(net, graph_id)
    with _lock:
        _store[graph_id] = Stored(net, undirected)
        while len(_store) > MAX_STORED:
            del _store[next(iter(_store))]
    return result


def _lookup(graph_id: str, *vertices: int) -> Stored:
    stored = _store.get(graph_id)
    if stored is None:
        raise HTTPException(404, "không có đồ thị này, hãy tải tệp lại")
    for v in vertices:
        if not 0 <= v < stored.net.graph.n:
            raise HTTPException(400, f"đỉnh không tồn tại: {v}")
    return stored


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@app.post("/api/graphs")
async def create_graph(
    request: Request, filename: str = "", directed: bool = False
) -> dict[str, Any]:
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_UPLOAD:
            raise HTTPException(413, f"tệp quá lớn (tối đa {MAX_UPLOAD // (1024 * 1024)} MB)")
    return await run_in_threadpool(_ingest, bytes(body), filename, directed)


@app.get("/api/graphs/{graph_id}/path")
def path(graph_id: str, source: int, target: int) -> dict[str, list[int] | None]:
    stored = _lookup(graph_id, source, target)
    return {"path": shortest_path(stored.net.graph, source, target)}


@app.get("/api/graphs/{graph_id}/walks")
def walks(graph_id: str, source: int, k: int) -> dict[str, list[str]]:
    stored = _lookup(graph_id, source)
    if not 0 <= k <= MAX_WALK_LENGTH:
        raise HTTPException(400, f"k phải trong 0..{MAX_WALK_LENGTH}")
    # Counts can exceed 2^53, so they are sent as strings.
    return {"counts": [str(c) for c in walk_counts(stored.net.graph, source, k)]}


@app.get("/api/graphs/{graph_id}/predict")
def predict(graph_id: str, source: int) -> dict[str, list[dict[str, float]]]:
    stored = _lookup(graph_id, source)
    scores = score_from(stored.undirected, source)
    best = sorted(scores, key=lambda v: (-scores[v].adamic_adar, v))[:TOP_CANDIDATES]
    return {
        "candidates": [
            {
                "node": v,
                "common": scores[v].common,
                "jaccard": scores[v].jaccard,
                "adamicAdar": scores[v].adamic_adar,
            }
            for v in best
        ]
    }


# Serve the built dashboard from the same process when `npm run build` has been run.
_DIST = Path(__file__).resolve().parents[3] / "frontend" / "dist"
if _DIST.is_dir():  # pragma: no cover
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="dashboard")
