"""B1. Nhập mạng từ CSV / GraphML, báo lỗi rõ ràng khi file sai định dạng (F1, R6)."""

from __future__ import annotations

import csv
import io
import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from .weighted import WeightedGraph

MAX_BYTES = 200 * 1024 * 1024
_SOURCE_NAMES = ("source", "src", "from", "u")
_TARGET_NAMES = ("target", "dst", "to", "v")
_WEIGHT_NAMES = ("weight", "w")
_TIME_NAMES = ("year", "time", "timestamp")


class GraphFormatError(ValueError):
    """Dữ liệu vào sai định dạng. `line` là số dòng (1-based) nếu xác định được."""

    def __init__(self, message: str, line: int | None = None) -> None:
        super().__init__(f"dòng {line}: {message}" if line is not None else message)
        self.line = line


@dataclass
class LoadedNetwork:
    graph: WeightedGraph
    # (u, v, weight, time) theo đúng thứ tự trong file; time = None nếu không có.
    edges: list[tuple[int, int, float, int | None]] = field(default_factory=list)

    @property
    def has_time(self) -> bool:
        return bool(self.edges) and all(e[3] is not None for e in self.edges)


def _decode(data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise GraphFormatError("file quá lớn (tối đa 200 MB)")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise GraphFormatError(f"file không phải UTF-8 (byte {exc.start})") from exc
    if "\x00" in text:
        raise GraphFormatError("file chứa ký tự NUL, có vẻ là file nhị phân")
    return text


def _weight(raw: str, line: int | None) -> float:
    try:
        value = float(raw)
    except ValueError:
        raise GraphFormatError(f"trọng số không phải số: {raw!r}", line) from None
    if not math.isfinite(value) or value <= 0:
        raise GraphFormatError(f"trọng số phải là số dương hữu hạn: {raw!r}", line)
    return value


def _time(raw: str, line: int | None) -> int:
    try:
        return int(raw)
    except ValueError:
        raise GraphFormatError(f"mốc thời gian phải là số nguyên: {raw!r}", line) from None


class _Ids:
    def __init__(self) -> None:
        self.labels: list[str] = []
        self.index: dict[str, int] = {}

    def get(self, label: str) -> int:
        if label not in self.index:
            self.index[label] = len(self.labels)
            self.labels.append(label)
        return self.index[label]


def _build(
    ids: _Ids, edges: list[tuple[int, int, float, int | None]], directed: bool
) -> LoadedNetwork:
    if not ids.labels:
        raise GraphFormatError("không có đỉnh nào trong dữ liệu")
    graph = WeightedGraph.from_edges(
        len(ids.labels), ((u, v, w) for u, v, w, _ in edges), directed, ids.labels
    )
    return LoadedNetwork(graph, edges)


def parse_csv(text: str, directed: bool = False) -> LoadedNetwork:
    """Cột bắt buộc: source,target. Tùy chọn: weight, year/time. Chấp nhận , ; hoặc tab."""
    if not text.strip():
        raise GraphFormatError("file rỗng")
    header_line = text.lstrip().splitlines()[0]
    delimiter = max(",;\t", key=header_line.count)
    reader = csv.reader(io.StringIO(text), delimiter=delimiter, strict=True)
    ids = _Ids()
    edges: list[tuple[int, int, float, int | None]] = []
    columns: dict[str, int] | None = None
    try:
        for row in reader:
            if not row or all(not c.strip() for c in row):
                continue
            line = reader.line_num
            cells = [c.strip() for c in row]
            if columns is None:
                columns = _header(cells, line)
                width = len(cells)
                continue
            if len(cells) != width:
                raise GraphFormatError(f"có {len(cells)} cột, tiêu đề có {width}", line)
            a, b = cells[columns["source"]], cells[columns["target"]]
            if not a or not b:
                raise GraphFormatError("thiếu đỉnh nguồn hoặc đỉnh đích", line)
            w = _weight(cells[columns["weight"]], line) if "weight" in columns else 1.0
            t = _time(cells[columns["time"]], line) if "time" in columns else None
            edges.append((ids.get(a), ids.get(b), w, t))
    except csv.Error as exc:
        raise GraphFormatError(f"CSV hỏng ({exc})", reader.line_num) from exc
    return _build(ids, edges, directed)


def _header(cells: list[str], line: int) -> dict[str, int]:
    lower = [c.lower() for c in cells]
    found: dict[str, int] = {}
    for key, names in (
        ("source", _SOURCE_NAMES),
        ("target", _TARGET_NAMES),
        ("weight", _WEIGHT_NAMES),
        ("time", _TIME_NAMES),
    ):
        for name in names:
            if name in lower:
                found[key] = lower.index(name)
                break
    if "source" not in found or "target" not in found:
        raise GraphFormatError("dòng tiêu đề phải có cột 'source' và 'target'", line)
    return found


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_graphml(text: str) -> LoadedNetwork:
    # Từ chối DTD: chặn tấn công mở rộng thực thể ("billion laughs").
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise GraphFormatError("GraphML không được chứa DOCTYPE/ENTITY")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise GraphFormatError(f"XML hỏng ({exc})", exc.position[0]) from exc
    if _local(root.tag) != "graphml":
        raise GraphFormatError("thẻ gốc phải là <graphml>")
    keys: dict[str, str] = {}
    for key in root:
        if _local(key.tag) == "key" and "id" in key.attrib:
            keys[key.attrib["id"]] = key.attrib.get("attr.name", key.attrib["id"]).lower()
    graph_el = next((c for c in root if _local(c.tag) == "graph"), None)
    if graph_el is None:
        raise GraphFormatError("không có thẻ <graph>")
    directed = graph_el.attrib.get("edgedefault") == "directed"

    ids = _Ids()
    declared: set[str] = set()
    for node in graph_el:
        if _local(node.tag) == "node":
            if "id" not in node.attrib:
                raise GraphFormatError("thẻ <node> thiếu thuộc tính id")
            declared.add(node.attrib["id"])
            ids.get(node.attrib["id"])

    edges: list[tuple[int, int, float, int | None]] = []
    for i, edge in enumerate((c for c in graph_el if _local(c.tag) == "edge"), start=1):
        a, b = edge.attrib.get("source"), edge.attrib.get("target")
        if a is None or b is None:
            raise GraphFormatError(f"cạnh thứ {i} thiếu source hoặc target")
        if a not in declared or b not in declared:
            raise GraphFormatError(f"cạnh thứ {i} trỏ tới đỉnh chưa khai báo: {a!r} - {b!r}")
        w, t = 1.0, None
        for data in edge:
            name = keys.get(data.attrib.get("key", ""), "")
            if name in _WEIGHT_NAMES:
                w = _weight((data.text or "").strip(), None)
            elif name in _TIME_NAMES:
                t = _time((data.text or "").strip(), None)
        edges.append((ids.get(a), ids.get(b), w, t))
    return _build(ids, edges, directed)


def load_bytes(data: bytes, filename: str, directed: bool = False) -> LoadedNetwork:
    """Điểm vào cho API: chọn bộ đọc theo đuôi file. GraphML tự khai báo hướng."""
    suffix = Path(filename).suffix.lower()
    if suffix in (".csv", ".tsv", ".txt"):
        return parse_csv(_decode(data), directed)
    if suffix in (".graphml", ".xml"):
        return parse_graphml(_decode(data))
    raise GraphFormatError(f"đuôi file không được hỗ trợ: {suffix or '(không có)'}")


def load_file(path: str | Path, directed: bool = False) -> LoadedNetwork:
    p = Path(path)
    return load_bytes(p.read_bytes(), p.name, directed)
