"""Shared Numba settings."""

from __future__ import annotations

import os

# Writing compiled kernels to disk lets a server with a slow CPU compile them once, when its
# image is built (deploy/warmup.py), instead of on the first request.
CACHE = os.environ.get("SNA_NUMBA_CACHE") == "1"
