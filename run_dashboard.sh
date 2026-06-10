#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
echo "=== Streamlit en http://localhost:8501 ==="
streamlit run app/dashboard/app.py --server.port 8501
