"""Server TẠM để chạy giao diện với lõi thật, cho đến khi có API FastAPI (A7).

Chỉ dùng thư viện chuẩn, chỉ nghe ở 127.0.0.1. Độ đo trung tâm và dự đoán liên
kết ở đây gọi NetworkX làm chỗ giữ chỗ cho A3, A4, A6 (không phải lõi của dự án).

    python frontend/dev_api.py            # http://127.0.0.1:8000  (phục vụ cả frontend/dist)
    python frontend/dev_api.py --mock     # sinh lại frontend/public/mock.json rồi thoát
"""

from __future__ import annotations

import json
import random
import sys
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from itertools import count
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import networkx as nx

WEB = Path(__file__).resolve().parent
sys.path.insert(0, str(WEB.parent / "src"))

from snainsight.community import leiden, louvain  # noqa: E402
from snainsight.components import bridges_and_articulation_points, strongly_connected_components  # noqa: E402
from snainsight.io import GraphFormatError, LoadedNetwork, load_bytes, parse_csv  # noqa: E402
from snainsight.paths import shortest_path, walk_counts  # noqa: E402
from snainsight.temporal import temporal_communities  # noqa: E402

MAX_UPLOAD = 20 * 1024 * 1024
MAX_SHOWN = 1500
MAX_K = 50
STORE: dict[str, LoadedNetwork] = {}
IDS = count(1)


def to_nx(net: LoadedNetwork) -> Any:
    g = net.graph
    h = nx.DiGraph() if g.directed else nx.Graph()
    h.add_nodes_from(range(g.n))
    h.add_edges_from((u, v) for u, v, _ in g.edges())
    return h


def analyse(net: LoadedNetwork, graph_id: str) -> dict[str, Any]:
    g = net.graph
    a, b = leiden(g), louvain(g)
    bridges, cuts = bridges_and_articulation_points(g)
    bridge_set, cut_set = set(bridges), set(cuts)
    h = to_nx(net)
    centrality = {"degree": nx.degree_centrality(h), "pagerank": nx.pagerank(h)}
    if g.n <= 2000:
        centrality["closeness"] = nx.closeness_centrality(h)
        centrality["betweenness"] = nx.betweenness_centrality(h)
    shown = set(sorted(range(g.n), key=lambda v: -h.degree(v))[:MAX_SHOWN])
    temporal = None
    if net.has_time:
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
            "events": [vars(e) for e in events],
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
        "articulation": sorted(cut_set),
        "bridgeCount": len(bridges),
        "components": len(strongly_connected_components(g)),
        "partitions": {
            "leiden": {"membership": a.membership, "modularity": a.modularity},
            "louvain": {"membership": b.membership, "modularity": b.modularity},
        },
        "centrality": {k: [c[v] for v in range(g.n)] for k, c in centrality.items()},
        "temporal": temporal,
    }


def predict(net: LoadedNetwork, source: int) -> list[dict[str, Any]]:
    h = to_nx(net).to_undirected()
    near = set(h[source])
    candidates = {w for v in near for w in h[v]} - near - {source}
    rows = []
    for v in candidates:
        common = near & set(h[v])
        union = near | set(h[v])
        adamic = next(iter(nx.adamic_adar_index(h, [(source, v)])))[2]
        rows.append(
            {
                "node": v,
                "common": len(common),
                "jaccard": len(common) / len(union),
                "adamicAdar": adamic,
            }
        )
    return sorted(rows, key=lambda r: (-r["adamicAdar"], r["node"]))[:10]


def demo_csv() -> str:
    """Mạng giả lập 2019-2023: ba nhóm, hai nhóm nhập lại rồi tách ra."""
    rng = random.Random(7)
    a, b, c = ([f"{p}{i:02d}" for i in range(1, 11)] for p in "ABC")
    plan = {2019: [a, b, c], 2020: [a, b, c], 2021: [a + b, c], 2022: [a + b, c], 2023: [a, b, c]}
    rows = ["source,target,year"]
    for year, groups in plan.items():
        for group in groups:
            for i, u in enumerate(group):
                for v in group[i + 1 :]:
                    if rng.random() < (0.5 if len(group) == 10 else 0.7):
                        rows.append(f"{u},{v},{year}")
        rows += [
            f"{rng.choice(a)},{rng.choice(c)},{year}",
            f"{rng.choice(b)},{rng.choice(c)},{year}",
        ]
    return "\n".join(rows) + "\n"


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=str(WEB / "dist"), **kwargs)

    def reply(self, data: object, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def fail(
        self, message: str, status: HTTPStatus = HTTPStatus.BAD_REQUEST, line: int | None = None
    ) -> None:
        self.reply({"error": message, "line": line}, status)

    def do_POST(self) -> None:
        url = urlsplit(self.path)
        if url.path != "/api/graphs":
            return self.fail("không có đường dẫn này", HTTPStatus.NOT_FOUND)
        query = parse_qs(url.query)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 <= length <= MAX_UPLOAD:
                return self.fail(
                    "tệp quá lớn (server tạm giới hạn 20 MB)", HTTPStatus.REQUEST_ENTITY_TOO_LARGE
                )
            net = load_bytes(
                self.rfile.read(length),
                query.get("filename", [""])[0],
                query.get("directed", ["0"])[0] == "1",
            )
        except GraphFormatError as err:
            return self.fail(str(err), line=err.line)
        except ValueError as err:
            return self.fail(str(err))
        graph_id = str(next(IDS))
        STORE[graph_id] = net
        while len(STORE) > 8:
            del STORE[next(iter(STORE))]
        self.reply(analyse(net, graph_id))

    def do_GET(self) -> None:
        url = urlsplit(self.path)
        parts = url.path.strip("/").split("/")
        if parts[0] != "api":
            return super().do_GET()
        if len(parts) != 4 or parts[1] != "graphs" or parts[2] not in STORE:
            return self.fail("không có đồ thị này, hãy tải tệp lại", HTTPStatus.NOT_FOUND)
        net, query = STORE[parts[2]], parse_qs(url.query)

        def number(name: str) -> int:
            value = int(query[name][0])
            if not 0 <= value < net.graph.n:
                raise ValueError(f"đỉnh không tồn tại: {value}")
            return value

        try:
            if parts[3] == "path":
                return self.reply(
                    {"path": shortest_path(net.graph, number("source"), number("target"))}
                )
            if parts[3] == "walks":
                k = int(query["k"][0])
                if not 0 <= k <= MAX_K:
                    raise ValueError(f"k phải trong 0..{MAX_K}")
                return self.reply(
                    {"counts": [str(c) for c in walk_counts(net.graph, number("source"), k)]}
                )
            if parts[3] == "predict":
                return self.reply({"candidates": predict(net, number("source"))})
        except (KeyError, ValueError) as err:
            return self.fail(f"tham số không hợp lệ: {err}")
        self.fail("không có đường dẫn này", HTTPStatus.NOT_FOUND)


def main() -> None:
    if "--mock" in sys.argv:
        out = WEB / "public" / "mock.json"
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(analyse(parse_csv(demo_csv()), "mock")), encoding="utf-8")
        (out.parent / "demo.csv").write_text(demo_csv(), encoding="utf-8")
        print(out)
        return
    print("http://127.0.0.1:8000", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()


if __name__ == "__main__":
    main()
