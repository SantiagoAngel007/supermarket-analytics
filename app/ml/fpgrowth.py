"""
Reglas de Asociación — FPGrowth (PySpark MLlib)
Lee las transacciones originales, construye canastas y entrena FPGrowth.
Persiste association_rules en SQLite.
"""

import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR  = PROJECT_ROOT / "DataSet"
DB_PATH      = PROJECT_ROOT / "data" / "supermarket.db"

os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.ml.fpm import FPGrowth
import sqlite3
import pandas as pd
import json


# soporte mínimo: patrón debe aparecer en ≥5% de las transacciones (~55k)
MIN_SUPPORT    = 0.05
MIN_CONFIDENCE = 0.30


def create_spark():
    return (
        SparkSession.builder
        .master("local[*]")
        .appName("SupermarketFPGrowth")
        .config("spark.driver.memory", "6g")
        .config("spark.driver.maxResultSize", "2g")
        .config("spark.sql.shuffle.partitions", "8")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )


def load_baskets(spark):
    """Construye una fila por transacción con lista de productos."""
    frames = []
    for store_id in ["102", "103", "107", "110"]:
        path = str(DATASET_DIR / "Transactions" / f"{store_id}_Tran.csv")
        df = (
            spark.read.csv(path, sep="|", header=False)
            .toDF("date", "store_id_raw", "customer_id", "products_raw")
            .withColumn("store_id", F.lit(store_id))
        )
        frames.append(df)

    uploaded = DATASET_DIR / "Transactions" / "uploaded.csv"
    if uploaded.exists():
        df_up = (
            spark.read.csv(str(uploaded), sep="|", header=False)
            .toDF("date", "store_id_raw", "customer_id", "products_raw")
            .withColumn("store_id", F.col("store_id_raw"))
        )
        frames.append(df_up)

    raw = frames[0]
    for f in frames[1:]:
        raw = raw.unionAll(f)

    baskets = (
        raw
        .withColumn("transaction_id",
                    F.concat_ws("|", "date", "store_id", "customer_id"))
        .withColumn("product_list",
                    F.split(F.trim(F.col("products_raw")), " "))
        .select("transaction_id", "customer_id", "product_list")
    )
    return baskets


def run():
    print("=== FPGrowth: Reglas de Asociación ===")

    spark = create_spark()
    spark.sparkContext.setLogLevel("ERROR")

    print("  Cargando canastas de transacciones...")
    baskets = load_baskets(spark)
    n_transactions = baskets.count()
    print(f"  Transacciones: {n_transactions:,}")

    print(f"  Entrenando FPGrowth (minSupport={MIN_SUPPORT}, minConfidence={MIN_CONFIDENCE})...")
    fpgrowth = FPGrowth(
        itemsCol="product_list",
        minSupport=MIN_SUPPORT,
        minConfidence=MIN_CONFIDENCE,
    )
    model = fpgrowth.fit(baskets)

    rules = model.associationRules
    n_rules = rules.count()
    print(f"  Reglas generadas: {n_rules:,}")

    if n_rules == 0:
        print("  Sin reglas con los umbrales actuales. Ajustando minSupport a 0.01...")
        fpgrowth2 = FPGrowth(
            itemsCol="product_list",
            minSupport=0.01,
            minConfidence=MIN_CONFIDENCE,
        )
        model = fpgrowth2.fit(baskets)
        rules = model.associationRules
        n_rules = rules.count()
        print(f"  Reglas generadas: {n_rules:,}")

    # Convertir listas a strings JSON para almacenar en SQLite
    rules_pd = (
        rules
        .withColumn("antecedent_str", F.to_json(F.col("antecedent")))
        .withColumn("consequent_str", F.to_json(F.col("consequent")))
        .select(
            F.col("antecedent_str").alias("antecedent"),
            F.col("consequent_str").alias("consequent"),
            F.round("confidence", 4).alias("confidence"),
            F.round("lift",       4).alias("lift"),
            F.round("support",    6).alias("support"),
        )
        .orderBy(F.desc("confidence"), F.desc("lift"))
        .toPandas()
    )

    # También guardar frequent itemsets (para el informe)
    freq_items_pd = (
        model.freqItemsets
        .withColumn("items_str", F.to_json(F.col("items")))
        .select(
            F.col("items_str").alias("items"),
            F.col("freq").alias("frequency"),
        )
        .orderBy(F.desc("freq"))
        .limit(200)
        .toPandas()
    )

    con = sqlite3.connect(str(DB_PATH))
    rules_pd.to_sql("association_rules", con, if_exists="replace", index=False)
    freq_items_pd.to_sql("frequent_itemsets", con, if_exists="replace", index=False)

    print(f"  ✓ association_rules:  {len(rules_pd):,} filas")
    print(f"  ✓ frequent_itemsets:  {len(freq_items_pd):,} filas")

    if len(rules_pd) > 0:
        print("\n  Top 5 reglas por confianza:")
        print(rules_pd[["antecedent","consequent","confidence","lift"]].head(5).to_string(index=False))

    con.close()
    spark.stop()
    print("\nFPGrowth completado.")


if __name__ == "__main__":
    run()
