"""B1/B7. Lấy dữ liệu mở từ OpenAlex (giấy phép CC0) và dựng mạng đồng tác giả."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from itertools import combinations
from typing import Any

API = "https://api.openalex.org"
USER_AGENT = "sna-insight-coursework/0.1"
PER_PAGE = 200
MAX_PAGED = 10_000
Fetch = Callable[[str], dict[str, Any]]


class OpenAlexError(RuntimeError):
    pass


def fetch_json(url: str, retries: int = 4) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                data: dict[str, Any] = json.load(response)
                return data
        except urllib.error.HTTPError as err:
            if err.code not in (429, 500, 502, 503) or attempt == retries - 1:
                raise OpenAlexError(f"OpenAlex trả lỗi {err.code} cho {url}") from err
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as err:
            if attempt == retries - 1:
                raise OpenAlexError(f"không đọc được {url}: {err}") from err
        time.sleep(2**attempt)
    raise OpenAlexError(f"hết số lần thử: {url}")


def _url(path: str, **params: object) -> str:
    return f"{API}/{path}?{urllib.parse.urlencode(params)}"


def find_institution(name: str, fetch: Fetch = fetch_json) -> tuple[str, str]:
    """Trả về (mã, tên) của cơ sở Việt Nam khớp tên nhất."""
    url = _url("institutions", search=name, filter="country_code:VN", **{"per-page": 1})
    results = fetch(url).get("results", [])
    if not results:
        raise OpenAlexError(f"không tìm thấy cơ sở: {name}")
    return results[0]["id"].rsplit("/", 1)[-1], results[0]["display_name"]


def iter_works(
    institution: str, first_year: int, last_year: int, fetch: Fetch = fetch_json
) -> Iterator[dict[str, Any]]:
    """Tải theo từng năm bằng `page=`: không cần API key, tối đa 10 000 bài mỗi năm."""
    for year in range(first_year, last_year + 1):
        page = 1
        while True:
            url = _url(
                "works",
                filter=f"institutions.id:{institution},publication_year:{year}",
                select="id,publication_year,authorships",
                page=page,
                **{"per-page": PER_PAGE},
            )
            data = fetch(url)
            yield from data.get("results", [])
            total = data.get("meta", {}).get("count", 0)
            if total > MAX_PAGED:
                raise OpenAlexError(f"năm {year} có {total} bài, vượt giới hạn {MAX_PAGED}")
            if page * PER_PAGE >= total:
                break
            page += 1


def coauthor_edges(
    works: Iterable[dict[str, Any]], institution: str, max_authors: int = 25
) -> tuple[list[tuple[str, str, int, int]], dict[str, str]]:
    """Cạnh (tác giả a, tác giả b, số bài chung, năm) giữa người thuộc cơ sở.

    Bài có hơn `max_authors` tác giả bị bỏ để tránh các clique khổng lồ.
    """
    counts: Counter[tuple[str, str, int]] = Counter()
    names: dict[str, str] = {}
    for work in works:
        year = work.get("publication_year")
        authorships = work.get("authorships") or []
        if not year or len(authorships) > max_authors:
            continue
        inside = set()
        for entry in authorships:
            if not any(
                (i.get("id") or "").endswith("/" + institution)
                for i in entry.get("institutions", [])
            ):
                continue
            author = entry.get("author") or {}
            if author.get("id"):
                key = author["id"].rsplit("/", 1)[-1]
                names[key] = author.get("display_name") or key
                inside.add(key)
        for a, b in combinations(sorted(inside), 2):
            counts[a, b, year] += 1
    edges = [(a, b, c, y) for (a, b, y), c in sorted(counts.items())]
    return edges, names
