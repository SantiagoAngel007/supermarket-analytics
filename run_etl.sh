#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
echo "=== ETL Pipeline ==="
python3 app/etl/pipeline.py
echo "Listo. DB en data/supermarket.db"
