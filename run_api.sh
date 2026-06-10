#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
echo "=== FastAPI en http://localhost:8000 ==="
uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload
