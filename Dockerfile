# Web server: the built dashboard and the API in one process.
#   docker compose up        -> http://localhost:8000
FROM node:24-slim AS frontend
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
# NUMBA_CPU_NAME=generic: the cache is built and used on possibly different CPUs.
ENV SNA_NUMBA_CACHE=1 NUMBA_CPU_NAME=generic PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
COPY pyproject.toml README.md LICENSE ./
COPY src/ src/
RUN pip install -e .
COPY frontend/public/ frontend/public/
COPY deploy/ deploy/
RUN python deploy/warmup.py
COPY --from=frontend /web/dist frontend/dist
EXPOSE 8000
CMD ["sh", "-c", "uvicorn snainsight.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
