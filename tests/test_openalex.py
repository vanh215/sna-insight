import io
import urllib.error
from email.message import Message

import pytest

from snainsight import openalex


def authorship(key, inst):
    return {
        "author": {"id": f"https://openalex.org/{key}", "display_name": key},
        "institutions": [{"id": inst}],
    }


def test_coauthor_edges_keep_only_institution_members():
    inside, outside = "https://openalex.org/I1", "https://openalex.org/I2"
    works = [
        {
            "publication_year": 2020,
            "authorships": [
                authorship("A2", inside),
                authorship("A1", inside),
                authorship("A3", outside),
            ],
        },
        {
            "publication_year": 2020,
            "authorships": [authorship("A1", inside), authorship("A2", inside)],
        },
        {"publication_year": None, "authorships": []},
        {"publication_year": 2021, "authorships": [authorship(f"B{i}", inside) for i in range(30)]},
    ]
    edges, names = openalex.coauthor_edges(works, "I1")
    assert edges == [("A1", "A2", 2, 2020)]
    assert set(names) == {"A1", "A2"}


def test_search_and_paging_with_fake_fetch():
    def fetch(url):
        if "institutions?" in url:
            return {"results": [{"id": "https://openalex.org/I9", "display_name": "Trường X"}]}
        first = "page=1&" in url
        return {"results": [{"id": "w1" if first else "w2"}], "meta": {"count": 201}}

    assert openalex.find_institution("x", fetch) == ("I9", "Trường X")
    assert [w["id"] for w in openalex.iter_works("I9", 2020, 2020, fetch)] == ["w1", "w2"]
    with pytest.raises(openalex.OpenAlexError):
        list(openalex.iter_works("I9", 2020, 2020, lambda url: {"meta": {"count": 20000}}))
    with pytest.raises(openalex.OpenAlexError):
        openalex.find_institution("x", lambda url: {"results": []})


def test_fetch_json_retries_then_fails(monkeypatch):
    monkeypatch.setattr(openalex.time, "sleep", lambda s: None)
    replies = [urllib.error.HTTPError("u", 429, "", Message(), None), io.BytesIO(b'{"a": 1}')]

    def urlopen(request, timeout):
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(openalex.urllib.request, "urlopen", urlopen)
    assert openalex.fetch_json("http://x") == {"a": 1}
    replies[:] = [urllib.error.HTTPError("u", 404, "", Message(), None)]
    with pytest.raises(openalex.OpenAlexError):
        openalex.fetch_json("http://x")
    replies[:] = [urllib.error.URLError("off")] * 2
    with pytest.raises(openalex.OpenAlexError):
        openalex.fetch_json("http://x", retries=2)
    with pytest.raises(openalex.OpenAlexError):
        openalex.fetch_json("http://x", retries=0)
