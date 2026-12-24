import json
import mimetypes
from pathlib import Path

import networkx as nx
import pytest
from fastapi.testclient import TestClient

from snainsight.api import main

client = TestClient(main.app)
FRONTEND = Path(__file__).resolve().parents[1] / "frontend" / "public"

TRIANGLE_TAIL = "source,target\na,b\nb,c\nc,a\nc,d\n"  # a=0 b=1 c=2 d=3


def upload(text: str, name: str = "g.csv", directed: int = 0) -> dict:  # type: ignore[type-arg]
    r = client.post(f"/api/graphs?filename={name}&directed={directed}", content=text.encode())
    assert r.status_code == 200, r.text
    return r.json()  # type: ignore[no-any-return]


def test_health() -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_graph_ids_cannot_be_guessed() -> None:
    first, second = upload(TRIANGLE_TAIL)["id"], upload(TRIANGLE_TAIL)["id"]
    assert first != second
    assert len(first) >= 16 and not first.isdigit()


def test_limits_can_be_lowered_for_a_small_server(monkeypatch: pytest.MonkeyPatch) -> None:
    assert main.limit("SNA_MAX_EXACT", 5000) == 5000
    monkeypatch.setenv("SNA_MAX_EXACT", "200")
    assert main.limit("SNA_MAX_EXACT", 5000) == 200
    monkeypatch.setenv("SNA_MAX_EXACT", "0")
    with pytest.raises(ValueError):
        main.limit("SNA_MAX_EXACT", 5000)


def test_scripts_are_served_as_javascript() -> None:
    assert mimetypes.guess_type("app.js")[0] == "text/javascript"


def test_analysis_of_demo_network_matches_reference() -> None:
    text = (FRONTEND / "demo.csv").read_text(encoding="utf-8")
    data = upload(text)
    mock = json.loads((FRONTEND / "mock.json").read_text(encoding="utf-8"))
    assert set(data) == set(mock)
    assert set(data["centrality"]) == set(mock["centrality"])
    assert data["temporal"]["slices"] and data["temporal"]["events"]

    ref = nx.Graph()
    ref.add_nodes_from(range(data["n"]))
    ref.add_edges_from((e["source"], e["target"]) for e in data["edges"])
    expected = {
        "degree": nx.degree_centrality(ref),
        "closeness": nx.closeness_centrality(ref),
        "betweenness": nx.betweenness_centrality(ref),
    }
    for name, values in expected.items():
        assert data["centrality"][name] == pytest.approx([values[v] for v in range(data["n"])])
    assert sum(data["centrality"]["pagerank"]) == pytest.approx(1.0)


def test_path_walks_and_prediction() -> None:
    data = upload(TRIANGLE_TAIL)
    base = f"/api/graphs/{data['id']}"
    assert client.get(f"{base}/path?source=0&target=3").json() == {"path": [0, 2, 3]}
    assert client.get(f"{base}/walks?source=0&k=2").json() == {"counts": ["2", "1", "1", "1"]}
    [first] = client.get(f"{base}/predict?source=3").json()["candidates"][:1]
    assert first["node"] == 0
    assert first["common"] == 1
    assert first["jaccard"] == pytest.approx(0.5)
    assert data["articulation"] == [2]
    assert data["bridgeCount"] == 1


def test_directed_graph_has_no_closeness() -> None:
    data = upload("source,target\na,b\nb,c\n", directed=1)
    assert data["directed"] is True
    assert set(data["centrality"]) == {"degree", "pagerank", "betweenness"}


def test_large_graph_skips_quadratic_measures(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main, "MAX_EXACT", 2)
    monkeypatch.setattr(main, "MAX_SHOWN", 2)
    data = upload(TRIANGLE_TAIL)
    assert set(data["centrality"]) == {"degree", "pagerank"}
    assert data["shown"] == [0, 2]


def test_format_error_reports_the_line() -> None:
    r = client.post("/api/graphs?filename=g.csv", content=b"source,target\na\n")
    assert r.status_code == 400
    assert r.json()["line"] == 2


def test_upload_size_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main, "MAX_UPLOAD", 10)
    r = client.post("/api/graphs?filename=g.csv", content=TRIANGLE_TAIL.encode())
    assert r.status_code == 413
    assert "error" in r.json()


@pytest.mark.parametrize(
    "query, status",
    [
        ("path?source=0&target=9", 400),
        ("path?source=0", 400),
        ("walks?source=0&k=51", 400),
        ("predict?source=-1", 400),
        ("nothing", 404),
    ],
)
def test_bad_requests(query: str, status: int) -> None:
    graph_id = upload(TRIANGLE_TAIL)["id"]
    r = client.get(f"/api/graphs/{graph_id}/{query}")
    assert r.status_code == status
    assert "error" in r.json()


def test_old_graphs_are_dropped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main, "MAX_STORED", 1)
    old = upload(TRIANGLE_TAIL)["id"]
    upload(TRIANGLE_TAIL)
    assert client.get(f"/api/graphs/{old}/predict?source=0").status_code == 404
