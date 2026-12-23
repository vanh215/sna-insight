"""B7/N4: mạng đồng tác giả của một đại học Việt Nam (dữ liệu OpenAlex, CC0).

    python experiments/coauthor_vn.py                      # tải (nếu chưa có) và phân tích
    python experiments/coauthor_vn.py --refresh            # tải lại

data/raw/coauthor_edges.csv (source,target,weight,year) là đầu vào cho A6: học trên các
năm trước, kiểm tra trên năm sau. Thư mục data/raw/ chứa tên người nên không commit.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from datetime import date

from _common import ROOT, save

from snainsight.community import leiden, modularity
from snainsight.components import bridges_and_articulation_points, strongly_connected_components
from snainsight.io import load_file
from snainsight.openalex import coauthor_edges, find_institution, iter_works
from snainsight.temporal import temporal_communities

DATA = ROOT / "data" / "raw"


def download(name: str, first: int, last: int) -> None:
    institution, display = find_institution(name)
    print(f"{display} ({institution}), {first}-{last}", flush=True)
    works = []
    for work in iter_works(institution, first, last):
        works.append(work)
        if len(works) % 2000 == 0:
            print(f"  đã tải {len(works)} bài", flush=True)
    edges, names = coauthor_edges(works, institution)
    DATA.mkdir(parents=True, exist_ok=True)
    with (DATA / "coauthor_edges.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["source", "target", "weight", "year"])
        writer.writerows(edges)
    meta = {
        "source": "OpenAlex API (https://api.openalex.org)",
        "license": "CC0",
        "access_date": date.today().isoformat(),
        "institution": display,
        "institution_id": institution,
        "years": [first, last],
        "works": len(works),
        "max_authors_per_work": 25,
    }
    (DATA / "coauthor_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (DATA / "coauthor_names.json").write_text(
        json.dumps(names, ensure_ascii=False), encoding="utf-8"
    )


def analyse() -> None:
    meta = json.loads((DATA / "coauthor_meta.json").read_text(encoding="utf-8"))
    net = load_file(DATA / "coauthor_edges.csv")
    g = net.graph
    components = sorted(strongly_connected_components(g), key=len, reverse=True)
    bridges, cuts = bridges_and_articulation_points(g)
    result = leiden(g, seed=0)
    sizes = sorted((len(c) for c in result.communities), reverse=True)
    slices, events = temporal_communities(net.edges, window=2)
    summary = {
        "meta": meta,
        "nodes": g.n,
        "edges": g.m,
        "components": len(components),
        "largest_component": len(components[0]),
        "bridges": len(bridges),
        "articulation_points": len(cuts),
        "leiden_communities": len(sizes),
        "leiden_modularity": modularity(g, result.membership),
        "largest_communities": sizes[:10],
        "slices": [
            {
                "years": [s.start, s.end],
                "nodes": sum(len(c.members) for c in s.communities),
                "communities": len(s.communities),
                "modularity": s.modularity,
            }
            for s in slices
        ],
        "events": {
            f"{year}:{kind}": n
            for (year, kind), n in sorted(Counter((e.start, e.kind) for e in events).items())
        },
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    save("coauthor_vn", summary)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", default="Hanoi University of Science and Technology")
    parser.add_argument("--years", default="2018-2025")
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    if args.refresh or not (DATA / "coauthor_edges.csv").exists():
        first, last = (int(x) for x in args.years.split("-"))
        download(args.name, first, last)
    analyse()


if __name__ == "__main__":
    main()
