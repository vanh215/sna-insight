"""Đồ thị CSR có trọng số, dùng cho phần B (nhập dữ liệu, Dijkstra, cộng đồng).

`Graph` (A2) không trọng số và bỏ khuyên, trong khi Louvain/Leiden cần trọng số và
khuyên sau mỗi lần gộp. Lớp này giữ cùng các thuộc tính n, indptr, indices,
directed và thêm weights, labels.

Quy ước:
- Vô hướng: mỗi cạnh {u, v} (u != v) lưu hai lần; khuyên lưu một lần.
- Cạnh lặp được gộp bằng cách cộng trọng số.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

import numpy as np
import numpy.typing as npt

from snainsight.graph import Graph


class WeightedGraph:
    def __init__(
        self,
        indptr: npt.NDArray[np.int64],
        indices: npt.NDArray[np.int64],
        weights: npt.NDArray[np.float64],
        directed: bool,
        labels: list[str],
    ) -> None:
        self.indptr = indptr
        self.indices = indices
        self.weights = weights
        self.directed = directed
        self.labels = labels

    @classmethod
    def from_graph(cls, g: Graph) -> WeightedGraph:
        """Chuyển đồ thị lõi (A2) sang dạng có trọng số 1."""
        weights = np.ones(len(g.indices), dtype=np.float64)
        return cls(g.indptr, g.indices, weights, g.directed, [str(i) for i in range(g.n)])

    @property
    def n(self) -> int:
        return len(self.indptr) - 1

    def edges(self) -> Iterable[tuple[int, int, float]]:
        """Mỗi cạnh đúng một lần (vô hướng: u <= v)."""
        ptr, idx, w = self.indptr.tolist(), self.indices.tolist(), self.weights.tolist()
        for u in range(self.n):
            for p in range(ptr[u], ptr[u + 1]):
                if self.directed or u <= idx[p]:
                    yield u, idx[p], w[p]

    @property
    def m(self) -> int:
        return sum(1 for _ in self.edges())

    def neighbors(self, u: int) -> npt.NDArray[np.int64]:
        return self.indices[self.indptr[u] : self.indptr[u + 1]]

    @classmethod
    def from_edges(
        cls,
        n: int,
        edges: Iterable[tuple[int, int] | tuple[int, int, float]],
        directed: bool = False,
        labels: Sequence[str] | None = None,
    ) -> WeightedGraph:
        src: list[int] = []
        dst: list[int] = []
        wgt: list[float] = []
        for e in edges:
            u, v = e[0], e[1]
            w = float(e[2]) if len(e) > 2 else 1.0
            if not (0 <= u < n and 0 <= v < n):
                raise ValueError(f"đỉnh ngoài khoảng 0..{n - 1}: ({u}, {v})")
            src.append(u)
            dst.append(v)
            wgt.append(w)
        s = np.asarray(src, dtype=np.int64)
        d = np.asarray(dst, dtype=np.int64)
        w_arr = np.asarray(wgt, dtype=np.float64)
        names = list(labels) if labels is not None else [str(i) for i in range(n)]
        return cls.from_arrays(n, s, d, w_arr, directed, names)

    @classmethod
    def from_arrays(
        cls,
        n: int,
        src: npt.NDArray[np.int64],
        dst: npt.NDArray[np.int64],
        wgt: npt.NDArray[np.float64],
        directed: bool,
        labels: list[str],
    ) -> WeightedGraph:
        if not directed:
            off = src != dst
            src, dst, wgt = (
                np.concatenate([src, dst[off]]),
                np.concatenate([dst, src[off]]),
                np.concatenate([wgt, wgt[off]]),
            )
        key = src * n + dst
        uniq, inverse = np.unique(key, return_inverse=True)
        summed = np.bincount(inverse, weights=wgt, minlength=len(uniq)).astype(np.float64)
        rows = uniq // max(n, 1)
        cols = uniq % max(n, 1)
        indptr = np.zeros(n + 1, dtype=np.int64)
        np.cumsum(np.bincount(rows, minlength=n), out=indptr[1:])
        return cls(indptr, cols.astype(np.int64), summed, directed, labels)
