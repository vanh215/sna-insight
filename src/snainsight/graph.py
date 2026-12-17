"""Core graph structure in CSR (compressed sparse row) form.

CSR keeps the graph in two flat integer arrays, which is what Numba needs for fast loops:
the neighbours of vertex ``v`` are ``indices[indptr[v]:indptr[v + 1]]``.

Owner: Trưởng nhóm (task A2). This is the shared interface for the whole project, so change it
only through a pull request that both members review.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

IntArray = npt.NDArray[np.int64]


@dataclass(frozen=True)
class Graph:
    """Unweighted graph on vertices ``0 .. n-1``.

    Undirected graphs store every edge in both directions. Self-loops and parallel edges are
    removed on construction.
    """

    n: int
    indptr: IntArray
    indices: IntArray
    directed: bool = False

    @classmethod
    def from_edges(
        cls, n: int, edges: Iterable[tuple[int, int]], directed: bool = False
    ) -> Graph:
        if n < 0:
            raise ValueError("n must be non-negative")
        pairs: set[tuple[int, int]] = set()
        for u, v in edges:
            if not (0 <= u < n and 0 <= v < n):
                raise ValueError(f"edge ({u}, {v}) has an endpoint outside 0..{n - 1}")
            if u == v:
                continue
            pairs.add((u, v))
            if not directed:
                pairs.add((v, u))
        ordered = sorted(pairs)
        indptr = np.zeros(n + 1, dtype=np.int64)
        for u, _ in ordered:
            indptr[u + 1] += 1
        np.cumsum(indptr, out=indptr)
        indices = np.array([v for _, v in ordered], dtype=np.int64)
        return cls(n=n, indptr=indptr, indices=indices, directed=directed)

    @property
    def m(self) -> int:
        """Number of edges (each undirected edge counted once)."""
        stored = int(self.indices.shape[0])
        return stored if self.directed else stored // 2

    def neighbors(self, v: int) -> IntArray:
        return self.indices[self.indptr[v] : self.indptr[v + 1]]

    def degree(self) -> IntArray:
        """Out-degree of every vertex (equals degree when undirected)."""
        return np.diff(self.indptr)
