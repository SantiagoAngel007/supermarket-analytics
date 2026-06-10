"""
Genera la tabla customer_products en SQLite.
Lee los 4 CSV de transacciones con pandas y construye la relacion
customer_id -> lista de productos comprados (deduplicada).
No requiere PySpark. Se ejecuta una sola vez sobre la DB existente.
"""

import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "supermarket.db"
TX_DIR = ROOT / "DataSet" / "Transactions"

_BASE_FILES = [
    TX_DIR / "102_Tran.csv",
    TX_DIR / "103_Tran.csv",
    TX_DIR / "107_Tran.csv",
    TX_DIR / "110_Tran.csv",
]
_UPLOADED = TX_DIR / "uploaded.csv"
CSV_FILES = _BASE_FILES + ([_UPLOADED] if _UPLOADED.exists() else [])


def build():
    print("Leyendo archivos de transacciones...")
    dfs = []
    for path in CSV_FILES:
        df = pd.read_csv(path, sep="|", header=None,
                         names=["date", "store_id", "customer_id", "products"])
        dfs.append(df[["customer_id", "products"]])
    raw = pd.concat(dfs, ignore_index=True)

    print(f"  {len(raw):,} transacciones cargadas")

    print("Construyendo relacion cliente -> productos...")
    rows = []
    for _, row in raw.iterrows():
        cid = int(row["customer_id"])
        products = str(row["products"]).split()
        for pid in products:
            rows.append((cid, int(pid)))

    pairs = pd.DataFrame(rows, columns=["customer_id", "product_id"])
    pairs = pairs.drop_duplicates()
    print(f"  {len(pairs):,} pares unicos cliente-producto")

    print("Guardando en SQLite...")
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("DROP TABLE IF EXISTS customer_products")
    pairs.to_sql("customer_products", conn, index=False, if_exists="replace")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_cp_customer ON customer_products(customer_id)")
    conn.commit()
    conn.close()

    print(f"  customer_products: {len(pairs):,} filas")
    print("Listo.")


if __name__ == "__main__":
    build()
