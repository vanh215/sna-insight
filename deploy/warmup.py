"""Compile every Numba kernel the server uses, so the image starts with a filled cache.

    SNA_NUMBA_CACHE=1 python deploy/warmup.py
"""

from __future__ import annotations

from pathlib import Path

from snainsight.api.main import analyse
from snainsight.io import load_bytes

demo = Path(__file__).resolve().parents[1] / "frontend" / "public" / "demo.csv"
result = analyse(load_bytes(demo.read_bytes(), "demo.csv", False), "warmup")
print(f"warm-up: n={result['n']}, measures={sorted(result['centrality'])}")
