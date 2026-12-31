# Development Guide

## Prerequisites

- Python 3.12
- Docker Desktop with Compose
- Git
- Node.js LTS when the web app is introduced

## Environment

1. Copy `.env.example` to `.env`.
2. Replace all local placeholder secrets.
3. Keep `.env` out of Git.

## Infrastructure

```powershell
docker compose up -d postgres redis minio
docker compose ps
```

## API

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
$env:PYTHONPATH = "apps/api/src"
uvicorn atlasops.main:app --reload
```

## Tests and lint

```powershell
$env:PYTHONPATH = "apps/api/src"
pytest
ruff check .
```

The initial readiness endpoint checks only the API process. PostgreSQL and Redis probes will be added with their integration modules. Do not use development passwords outside a local disposable environment.
