#!/bin/bash
# Ejecuta K-Means, FPGrowth y construccion de historial de clientes.
# No re-ejecuta el ETL. Requiere data/supermarket.db.
set -e
cd "$(dirname "$0")"
echo "=== Análisis Avanzado — PySpark MLlib ==="
echo ""
echo "[1/3] K-Means: segmentación de clientes..."
python3 app/ml/kmeans.py
echo ""
echo "[2/3] FPGrowth: reglas de asociación..."
python3 app/ml/fpgrowth.py
echo ""
echo "[3/3] Historial cliente-producto (recomendaciones personalizadas)..."
python3 app/etl/build_customer_products.py
echo ""
echo "Listo. Tablas generadas: cluster_segments, cluster_summary, association_rules, frequent_itemsets, customer_products"
