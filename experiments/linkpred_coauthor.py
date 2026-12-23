"""N4: dự đoán liên kết trên mạng đồng tác giả, chia theo năm, dùng mã A6.

Chạy coauthor_vn.py trước để có data/raw/coauthor_edges.csv.

Học trên các cạnh đến hết năm Y, kiểm tra trên các cặp đồng tác giả MỚI sau năm Y.
Hai cách lấy tập đỉnh:
- "known": chỉ tác giả đã có trong tập học (cạnh chạm tác giả mới bị bỏ);
- "all": mọi tác giả. Tác giả mới không có láng giềng trong tập học nên luôn được 0 điểm.

    python experiments/linkpred_coauthor.py
"""

from __future__ import annotations

import json
import statistics

from _common import ROOT, machine, save

from snainsight.graph import Graph
from snainsight.io import load_file
from snainsight.linkpred import evaluate, score_pairs, split_by_time

DATA = ROOT / "data" / "raw"
LAST_TRAIN_YEARS = (2022, 2023, 2024)
SEEDS = range(5)
NEGATIVES = 100_000
METHODS = ("common", "jaccard", "adamic_adar")

Edge = tuple[int, int, float]


def known_authors(edges: list[Edge], year: int) -> tuple[int, list[Edge]]:
    """Giữ các cạnh giữa những tác giả đã xuất hiện đến hết năm `year`, đánh số lại."""
    known = sorted({x for u, v, t in edges if t <= year for x in (u, v)})
    ids = {v: i for i, v in enumerate(known)}
    return len(ids), [(ids[u], ids[v], t) for u, v, t in edges if u in ids and v in ids]


def run(n: int, edges: list[Edge], year: int) -> dict[str, object]:
    # split_by_time cắt tại cạnh thứ ceil(f * số cạnh). Trừ 0,5 để điểm cắt rơi đúng
    # vào cạnh cuối cùng của năm `year`, không phụ thuộc sai số làm tròn.
    count = sum(t <= year for *_, t in edges)
    fraction = (count - 0.5) / len(edges)
    train, test = split_by_time(edges, fraction)
    old = {(min(u, v), max(u, v)) for u, v, t in edges if t <= year}
    new = {(min(u, v), max(u, v)) for u, v, t in edges if t > year}
    assert set(train) == old and set(test) == new - old, "điểm cắt không đúng năm"

    close = score_pairs(Graph.from_edges(n, train))
    runs = [evaluate(n, edges, fraction, 10, NEGATIVES, seed) for seed in SEEDS]
    at_100 = evaluate(n, edges, fraction, 100, 1, 0)  # precision@k không phụ thuộc mẫu âm
    methods = {}
    for name in METHODS:
        aucs = [r[name]["auc"] for r in runs]
        methods[name] = {
            "auc": statistics.mean(aucs),
            "auc_min": min(aucs),
            "auc_max": max(aucs),
            "precision_at_10": runs[0][name]["precision_at_k"],
            "precision_at_100": at_100[name]["precision_at_k"],
        }
    return {
        "n": n,
        "train_pairs": len(train),
        "test_pairs": len(test),
        "test_pairs_at_distance_2": sum(pair in close for pair in test) / len(test),
        "random_precision": len(test) / (n * (n - 1) // 2 - len(train)),
        "methods": methods,
    }


def main() -> None:
    net = load_file(DATA / "coauthor_edges.csv")
    edges = [(u, v, float(t)) for u, v, _, t in net.edges if t is not None]
    meta = json.loads((DATA / "coauthor_meta.json").read_text(encoding="utf-8"))
    rows = []
    for year in LAST_TRAIN_YEARS:
        for setting in ("known", "all"):
            n, subset = known_authors(edges, year) if setting == "known" else (net.graph.n, edges)
            row = {"train_until": year, "setting": setting, **run(n, subset, year)}
            rows.append(row)
            print(
                f"<= {year} {setting:5s} n={row['n']:5d} train={row['train_pairs']:6d} "
                f"test={row['test_pairs']:6d} cách 2={row['test_pairs_at_distance_2']:.3f} "
                f"ngẫu nhiên={row['random_precision']:.5f}"
            )
            for name, m in row["methods"].items():  # type: ignore[attr-defined]
                print(
                    f"     {name:12s} AUC={m['auc']:.4f} [{m['auc_min']:.4f}, {m['auc_max']:.4f}] "
                    f"P@10={m['precision_at_10']:.2f} P@100={m['precision_at_100']:.2f}"
                )
    save(
        "linkpred_coauthor",
        {
            "machine": machine(),
            "data": meta,
            "negatives": NEGATIVES,
            "seeds": list(SEEDS),
            "rows": rows,
        },
    )


if __name__ == "__main__":
    main()
