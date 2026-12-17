"""Service layer (REST API). Owner: Trưởng nhóm (task A7)."""

from __future__ import annotations

from fastapi import FastAPI

from snainsight import __version__

app = FastAPI(title="SNA-Insight", version=__version__)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}
