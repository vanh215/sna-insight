"""Giao diện tối thiểu chung của `Graph` (A2) và `WeightedGraph`."""

from __future__ import annotations

from typing import Protocol

import numpy as np
import numpy.typing as npt


class CSR(Protocol):
    @property
    def n(self) -> int: ...
    @property
    def indptr(self) -> npt.NDArray[np.int64]: ...
    @property
    def indices(self) -> npt.NDArray[np.int64]: ...
    @property
    def directed(self) -> bool: ...
