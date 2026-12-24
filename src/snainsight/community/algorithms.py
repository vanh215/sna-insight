"""B3. Độ đo mô-đun, Louvain (Blondel 2008) và Leiden (Traag 2019). F4, T3.

Đồ thị có hướng được đối xứng hóa (cộng trọng số hai chiều) trước khi xử lý.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import numpy.typing as npt
from numba import njit

from ..graph import Graph
from ..jit import CACHE
from ..weighted import WeightedGraph
from . import kernels

IntArray = npt.NDArray[np.int64]
FloatArray = npt.NDArray[np.float64]

_move_jit = njit(cache=CACHE)(kernels.move_nodes)
_refine_jit = njit(cache=CACHE)(kernels.refine_nodes)


@dataclass
class CommunityResult:
    membership: list[int]
    modularity: float
    levels: int

    @property
    def communities(self) -> list[list[int]]:
        groups: list[list[int]] = [[] for _ in range(max(self.membership, default=-1) + 1)]
        for v, c in enumerate(self.membership):
            groups[c].append(v)
        return groups


def _undirected(g: Graph | WeightedGraph) -> WeightedGraph:
    if isinstance(g, Graph):
        g = WeightedGraph.from_graph(g)
    if not g.directed:
        return g
    return WeightedGraph.from_edges(g.n, g.edges(), False, g.labels)


def _rows(g: WeightedGraph) -> IntArray:
    return np.repeat(np.arange(g.n, dtype=np.int64), np.diff(g.indptr))


def _degrees(g: WeightedGraph, rows: IntArray) -> FloatArray:
    """Bậc có trọng số; khuyên được tính hai lần."""
    deg = np.bincount(rows, weights=g.weights, minlength=g.n).astype(np.float64)
    loops = rows == g.indices
    deg[rows[loops]] += g.weights[loops]
    return deg


def modularity(
    g: Graph | WeightedGraph, membership: Sequence[int] | IntArray, gamma: float = 1.0
) -> float:
    """Q = tổng theo cộng đồng c của [ L_c/m - gamma (K_c / 2m)^2 ]."""
    g = _undirected(g)
    comm = np.asarray(membership, dtype=np.int64)
    if len(comm) != g.n:
        raise ValueError("membership phải có đúng một nhãn cho mỗi đỉnh")
    rows = _rows(g)
    deg = _degrees(g, rows)
    two_m = float(deg.sum())
    if two_m == 0:
        return 0.0
    _, comm = np.unique(comm, return_inverse=True)
    same = comm[rows] == comm[g.indices]
    once = rows <= g.indices
    internal = float(g.weights[same & once].sum())
    totals = np.bincount(comm, weights=deg)
    return float(internal / (two_m / 2) - gamma * np.sum((totals / two_m) ** 2))


def _renumber(labels: IntArray) -> IntArray:
    """Đổi nhãn thành 0..c-1 theo thứ tự xuất hiện đầu tiên.

    Nhãn là số trong [0, len(labels)) nên chỉ cần sắp xếp c giá trị thay vì n.
    """
    n = len(labels)
    first = np.full(n, n, dtype=np.int64)
    first[labels[::-1]] = np.arange(n - 1, -1, -1)  # lần ghi cuối = vị trí đầu tiên
    used = np.flatnonzero(first < n)
    rank = np.empty(n, dtype=np.int64)
    rank[used[np.argsort(first[used])]] = np.arange(len(used))
    return np.asarray(rank[labels], dtype=np.int64)


def _aggregate(g: WeightedGraph, comm: IntArray) -> WeightedGraph:
    """Gộp mỗi cộng đồng thành một đỉnh; cạnh trong cộng đồng thành khuyên."""
    rows = _rows(g)
    once = rows <= g.indices
    n = int(comm.max()) + 1
    return WeightedGraph.from_arrays(
        n, comm[rows[once]], comm[g.indices[once]], g.weights[once], False, [""] * n
    )


def _resolve(engine: str) -> bool:
    if engine not in ("auto", "python", "numba"):
        raise ValueError("engine phải là 'auto', 'python' hoặc 'numba'")
    return engine != "python"


def _call(
    fn: Any, jit: Any, use_jit: bool, arrays: list[npt.NDArray[Any]], *scalars: float
) -> None:
    """Gọi kernel; bản Python thuần chạy trên list rồi chép kết quả về mảng."""
    if use_jit:
        jit(*arrays, *scalars)
        return
    lists = [a.tolist() for a in arrays]
    fn(*lists, *scalars)
    for array, values in zip(arrays, lists, strict=True):
        array[:] = values


def _local_move(
    g: WeightedGraph,
    deg: FloatArray,
    comm: IntArray,
    m: float,
    gamma: float,
    rng: np.random.Generator,
    use_jit: bool,
) -> None:
    n = g.n
    tot = np.bincount(comm, weights=deg, minlength=n).astype(np.float64)
    size = np.bincount(comm, minlength=n).astype(np.int64)
    arrays = [
        g.indptr, g.indices, g.weights, deg, comm, tot, size,
        rng.permutation(n).astype(np.int64),
        np.ones(n, dtype=np.int64),
        np.zeros(n, dtype=np.int64),
        np.full(n, -1.0),
        np.zeros(n, dtype=np.int64),
    ]  # fmt: skip
    _call(kernels.move_nodes, _move_jit, use_jit, arrays, gamma, m)


def _refine(
    g: WeightedGraph,
    deg: FloatArray,
    parent: IntArray,
    m: float,
    gamma: float,
    theta: float,
    rng: np.random.Generator,
    use_jit: bool,
) -> IntArray:
    n = g.n
    rows = _rows(g)
    inside = (parent[rows] == parent[g.indices]) & (rows != g.indices)
    cut = np.bincount(rows[inside], weights=g.weights[inside], minlength=n).astype(np.float64)
    ref = np.arange(n, dtype=np.int64)
    arrays = [
        g.indptr, g.indices, g.weights, deg, parent,
        np.bincount(parent, weights=deg, minlength=n).astype(np.float64),
        ref,
        deg.copy(),
        np.ones(n, dtype=np.int64),
        cut,
        rng.permutation(n).astype(np.int64),
        rng.random(n),
        np.full(n, -1.0),
        np.zeros(n, dtype=np.int64),
        np.zeros(n, dtype=np.float64),
    ]  # fmt: skip
    _call(kernels.refine_nodes, _refine_jit, use_jit, arrays, gamma, m, theta)
    return ref


def louvain(
    g: Graph | WeightedGraph, gamma: float = 1.0, seed: int = 0, engine: str = "auto"
) -> CommunityResult:
    use_jit = _resolve(engine)
    base = _undirected(g)
    rng = np.random.default_rng(seed)
    membership = np.arange(base.n, dtype=np.int64)
    level = base
    levels = 0
    m = float(_degrees(base, _rows(base)).sum()) / 2
    while m > 0:
        comm = np.arange(level.n, dtype=np.int64)
        _local_move(level, _degrees(level, _rows(level)), comm, m, gamma, rng, use_jit)
        comm = _renumber(comm)
        if int(comm.max()) + 1 == level.n:
            break
        levels += 1
        membership = comm[membership]
        level = _aggregate(level, comm)
    membership = _renumber(membership)
    return CommunityResult(membership.tolist(), modularity(base, membership, gamma), levels)


def leiden(
    g: Graph | WeightedGraph,
    gamma: float = 1.0,
    seed: int = 0,
    engine: str = "auto",
    theta: float = 0.01,
) -> CommunityResult:
    """Di chuyển cục bộ -> tinh chỉnh -> gộp theo phân hoạch TINH CHỈNH."""
    use_jit = _resolve(engine)
    base = _undirected(g)
    rng = np.random.default_rng(seed)
    node_of = np.arange(base.n, dtype=np.int64)  # đỉnh gốc -> đỉnh ở mức hiện tại
    level = base
    comm = np.arange(base.n, dtype=np.int64)
    levels = 0
    m = float(_degrees(base, _rows(base)).sum()) / 2
    final = comm
    while m > 0:
        deg = _degrees(level, _rows(level))
        _local_move(level, deg, comm, m, gamma, rng, use_jit)
        comm = _renumber(comm)
        if int(comm.max()) + 1 == level.n:  # mỗi cộng đồng là một đỉnh: xong
            final = node_of
            break
        refined = _renumber(_refine(level, deg, comm, m, gamma, theta, rng, use_jit))
        n_refined = int(refined.max()) + 1
        if n_refined == level.n:
            # Tinh chỉnh không gộp được gì. Gộp theo thành phần liên thông của từng
            # cộng đồng để vẫn tiến triển mà không tạo đỉnh gộp bị đứt.
            refined = _renumber(split_disconnected(level, comm))
            n_refined = int(refined.max()) + 1
            if n_refined == level.n:
                final = node_of
                break
        parent_of_refined = np.zeros(n_refined, dtype=np.int64)
        parent_of_refined[refined] = comm
        levels += 1
        node_of = refined[node_of]
        level = _aggregate(level, refined)
        comm = _renumber(parent_of_refined)
    membership = _renumber(final)
    return CommunityResult(membership.tolist(), modularity(base, membership, gamma), levels)


def split_disconnected(g: WeightedGraph, comm: IntArray) -> IntArray:
    """Tách mỗi cộng đồng thành các thành phần liên thông của đồ thị con cảm sinh."""
    ptr, adj, c = g.indptr.tolist(), g.indices.tolist(), comm.tolist()
    out = [-1] * g.n
    label = 0
    for root in range(g.n):
        if out[root] != -1:
            continue
        out[root] = label
        stack = [root]
        while stack:
            u = stack.pop()
            for v in adj[ptr[u] : ptr[u + 1]]:
                if out[v] == -1 and c[v] == c[root]:
                    out[v] = label
                    stack.append(v)
        label += 1
    return np.asarray(out, dtype=np.int64)


def disconnected_communities(g: Graph | WeightedGraph, membership: Sequence[int]) -> int:
    """Số cộng đồng không liên thông (dùng để so Louvain với Leiden)."""
    g = _undirected(g)
    comm = np.asarray(membership, dtype=np.int64)
    pieces = split_disconnected(g, comm)
    per_community: dict[int, set[int]] = {}
    for c, p in zip(comm.tolist(), pieces.tolist(), strict=True):
        per_community.setdefault(c, set()).add(p)
    return sum(1 for parts in per_community.values() if len(parts) > 1)
