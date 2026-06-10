"""
FastAPI — REST API para el dashboard de Streamlit.
"""

from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
import sqlite3
import pandas as pd
import numpy as np
import json
import subprocess
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH      = PROJECT_ROOT / "data" / "supermarket.db"
UPLOAD_PATH  = PROJECT_ROOT / "DataSet" / "Transactions" / "uploaded.csv"
STATUS_FILE  = PROJECT_ROOT / "data" / "ingest_status.json"

app = FastAPI(title="Supermarket Analytics API", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)


def get_con():
    if not DB_PATH.exists():
        raise HTTPException(503, "Base de datos no encontrada. Ejecuta el ETL primero.")
    return sqlite3.connect(str(DB_PATH))


def q(sql: str, params=()) -> pd.DataFrame:
    con = get_con()
    df = pd.read_sql_query(sql, con, params=params)
    con.close()
    return df


@app.get("/api/metrics")
def metrics():
    df = q("SELECT * FROM global_metrics LIMIT 1")
    return df.iloc[0].to_dict()


@app.get("/api/top-products")
def top_products(limit: int = 10):
    df = q(f"SELECT product_id, total_units FROM top_products LIMIT {limit}")
    return df.to_dict(orient="records")


@app.get("/api/top-clients")
def top_clients(limit: int = 10):
    df = q(f"SELECT customer_id, total_units FROM top_clients LIMIT {limit}")
    return df.to_dict(orient="records")


@app.get("/api/categories")
def categories():
    df = q("SELECT * FROM category_stats WHERE category_name IS NOT NULL ORDER BY total_units DESC")
    return df.to_dict(orient="records")


@app.get("/api/time-series")
def time_series(granularity: str = "daily"):
    if granularity == "weekly":
        df = q("""
            SELECT
                strftime('%Y-W%W', date) AS period,
                SUM(total_units)         AS total_units,
                SUM(total_transactions)  AS total_transactions
            FROM daily_sales
            GROUP BY period ORDER BY period
        """)
    else:
        df = q("""
            SELECT date AS period,
                   SUM(total_units)        AS total_units,
                   SUM(total_transactions) AS total_transactions
            FROM daily_sales
            GROUP BY date ORDER BY date
        """)
    return df.to_dict(orient="records")


@app.get("/api/time-series/store")
def time_series_store():
    df = q("SELECT date, store_id, total_units, total_transactions FROM daily_sales ORDER BY date, store_id")
    return df.to_dict(orient="records")


@app.get("/api/peak-days")
def peak_days():
    df = q("SELECT weekday, month, total_units, total_transactions FROM peak_days")
    return df.to_dict(orient="records")


@app.get("/api/boxplot/category")
def boxplot_category():
    df = q("SELECT customer_id, category_name, total_units FROM customer_category WHERE category_name IS NOT NULL")
    return df.to_dict(orient="records")


@app.get("/api/boxplot/store")
def boxplot_store():
    df = q("SELECT store_id, total_units FROM daily_sales")
    return df.to_dict(orient="records")


@app.get("/api/heatmap")
def heatmap():
    df = q("""
        SELECT frequency, total_volume, distinct_products, distinct_categories,
               CAST(total_items AS FLOAT) / NULLIF(frequency, 0) AS avg_basket_size
        FROM features_cliente WHERE frequency > 0
    """)
    corr = df.corr().round(3)
    return {
        "columns": list(corr.columns),
        "matrix": corr.values.tolist()
    }


@app.get("/api/features")
def features():
    df = q("SELECT * FROM features_cliente ORDER BY total_volume DESC LIMIT 500")
    return df.to_dict(orient="records")


# ── Análisis Avanzado ────────────────────────────────────────────────────────

@app.get("/api/segments")
def segments():
    """Resumen de los 4 clusters K-Means."""
    df = q("SELECT * FROM cluster_summary ORDER BY avg_volume DESC")
    return df.to_dict(orient="records")


@app.get("/api/segments/scatter")
def segments_scatter(limit: int = 3000):
    """Muestra de clientes con su cluster asignado para scatter plot."""
    df = q(f"""
        SELECT f.customer_id, f.frequency, f.total_volume,
               f.distinct_products, f.distinct_categories,
               s.cluster_id,
               c.cluster_label
        FROM features_cliente f
        JOIN cluster_segments s ON f.customer_id = s.customer_id
        JOIN cluster_summary  c ON s.cluster_id  = c.cluster_id
        ORDER BY RANDOM()
        LIMIT {limit}
    """)
    return df.to_dict(orient="records")


@app.get("/api/recommendations/top")
def top_rules(limit: int = 20):
    """Top reglas por confianza."""
    df = q(
        f"SELECT antecedent, consequent, confidence, lift, support "
        f"FROM association_rules ORDER BY confidence DESC LIMIT {limit}"
    )
    import json
    records = []
    for _, row in df.iterrows():
        records.append({
            "antecedent": json.loads(row["antecedent"]),
            "consequent": json.loads(row["consequent"]),
            "confidence": row["confidence"],
            "lift":       row["lift"],
            "support":    row["support"],
        })
    return records


@app.get("/api/recommendations/{product_id}")
def recommendations(product_id: str):
    """Reglas donde el producto aparece como antecedente."""
    rows = q(
        "SELECT antecedent, consequent, confidence, lift, support "
        "FROM association_rules "
        "WHERE antecedent LIKE ? "
        "ORDER BY confidence DESC LIMIT 20",
        params=(f'%"{product_id}"%',)
    )
    import json
    results = []
    for _, row in rows.iterrows():
        ant = json.loads(row["antecedent"])
        con = json.loads(row["consequent"])
        if product_id in ant:
            results.append({
                "antecedent":  ant,
                "consequent":  con,
                "confidence":  row["confidence"],
                "lift":        row["lift"],
                "support":     row["support"],
            })
    return results


@app.get("/api/recommendations/client/{customer_id}")
def recommendations_client(customer_id: int, limit: int = 10):
    """
    Dado un cliente, recomienda productos que aún no ha comprado.
    Lógica: busca reglas de asociación cuyo antecedente contenga algún
    producto del historial del cliente, y retorna los consecuentes
    que el cliente todavía no ha comprado, ordenados por confianza.
    """
    import json

    # Productos que el cliente ya compró
    bought_df = q(
        "SELECT product_id FROM customer_products WHERE customer_id = ?",
        params=(customer_id,)
    )
    if bought_df.empty:
        raise HTTPException(404, f"Cliente {customer_id} no encontrado.")

    bought = set(str(p) for p in bought_df["product_id"].tolist())

    # Todas las reglas de asociación
    rules_df = q(
        "SELECT antecedent, consequent, confidence, lift, support "
        "FROM association_rules ORDER BY confidence DESC"
    )

    results = []
    seen_consequents = set()

    for _, row in rules_df.iterrows():
        ant = json.loads(row["antecedent"])
        con = json.loads(row["consequent"])
        ant_set = set(str(p) for p in ant)
        con_set = set(str(p) for p in con)

        # El antecedente debe tener al menos un producto del historial
        if not ant_set & bought:
            continue

        # El consecuente no debe estar ya comprado
        new_products = con_set - bought
        if not new_products:
            continue

        key = frozenset(new_products)
        if key in seen_consequents:
            continue
        seen_consequents.add(key)

        results.append({
            "recommended_products": sorted(new_products),
            "because_you_bought":   sorted(ant_set & bought),
            "confidence":           round(row["confidence"], 4),
            "lift":                 round(row["lift"], 4),
            "support":              round(row["support"], 4),
        })

        if len(results) >= limit:
            break

    return {
        "customer_id":      customer_id,
        "products_bought":  len(bought),
        "recommendations":  results,
    }


# ── Ingesta de nuevos datos ───────────────────────────────────────────────────

@app.get("/api/upload/status")
def upload_status():
    if not STATUS_FILE.exists():
        return {"status": "idle", "message": "Ninguna ingesta ejecutada aún.", "updated_at": None}
    return json.loads(STATUS_FILE.read_text())


@app.post("/api/upload")
async def upload_data(file: UploadFile = File(...)):
    current = upload_status()
    if current.get("status") == "running":
        raise HTTPException(409, "Ya hay un proceso de ingesta en ejecución. Espera a que termine.")

    if not file.filename.endswith(".csv"):
        raise HTTPException(400, "Solo se aceptan archivos CSV.")

    content = await file.read()
    UPLOAD_PATH.write_bytes(content)

    ingest_script = PROJECT_ROOT / "app" / "etl" / "ingest.py"
    subprocess.Popen(
        [sys.executable, str(ingest_script)],
        cwd=str(PROJECT_ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    return {"status": "started", "message": "Pipeline de ingesta iniciado en segundo plano.", "rows_received": len(content.splitlines())}
