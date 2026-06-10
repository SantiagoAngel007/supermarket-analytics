"""
ETL Pipeline — PySpark
Procesa 4 tiendas, genera todas las tablas agregadas y las persiste en SQLite.
No materializa las transacciones crudas en memoria; solo tablas compactas.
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
import sqlite3
import pandas as pd


def create_spark():
    return (
        SparkSession.builder
        .master("local[*]")
        .appName("SupermarketETL")
        .config("spark.driver.memory", "3g")
        .config("spark.executor.memory", "3g")
        .config("spark.sql.shuffle.partitions", "16")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )


def load_reference_data(spark):
    categories = spark.read.csv(
        str(DATASET_DIR / "Products" / "Categories.csv"),
        sep="|", header=False
    ).toDF("category_id", "category_name")

    product_category = spark.read.csv(
        str(DATASET_DIR / "Products" / "ProductCategory.csv"),
        sep="|", header=True
    ).toDF("product_id", "category_id")

    return categories, product_category


def load_raw_transactions(spark):
    frames = []
    for store_id in ["102", "103", "107", "110"]:
        path = str(DATASET_DIR / "Transactions" / f"{store_id}_Tran.csv")
        df = (
            spark.read.csv(path, sep="|", header=False)
            .toDF("date", "store_id_raw", "customer_id", "products_raw")
            .withColumn("store_id", F.lit(store_id))
            .select("date", "store_id", "customer_id", "products_raw")
        )
        frames.append(df)

    uploaded = DATASET_DIR / "Transactions" / "uploaded.csv"
    if uploaded.exists():
        df_up = (
            spark.read.csv(str(uploaded), sep="|", header=False)
            .toDF("date", "store_id_raw", "customer_id", "products_raw")
            .withColumn("store_id", F.col("store_id_raw"))
            .select("date", "store_id", "customer_id", "products_raw")
        )
        frames.append(df_up)
        print(f"  + uploaded.csv incluido en el ETL")

    result = frames[0]
    for f in frames[1:]:
        result = result.unionAll(f)
    return result


def build_exploded(spark, categories, product_category):
    """DataFrame explodido: una fila por (transaccion, producto). No se colecta."""
    raw = load_raw_transactions(spark)
    exploded = (
        raw
        .withColumn("product_id", F.explode(F.split(F.col("products_raw"), " ")))
        .withColumn("product_id", F.trim(F.col("product_id")))
        .filter(F.col("product_id") != "")
        .select("date", "store_id", "customer_id", "product_id")
    )
    with_cat = (
        exploded
        .join(product_category, on="product_id", how="left")
        .join(categories,       on="category_id", how="left")
    )
    return with_cat


def save(df_spark, table: str, con):
    pdf = df_spark.toPandas()
    pdf.to_sql(table, con, if_exists="replace", index=False)
    print(f"  ✓ {table}: {len(pdf):,} filas")
    return pdf


def run():
    print("Iniciando ETL con PySpark...")
    DB_PATH.parent.mkdir(exist_ok=True)

    spark = create_spark()
    spark.sparkContext.setLogLevel("ERROR")

    print("Cargando datos de referencia...")
    categories, product_category = load_reference_data(spark)

    print("Construyendo DataFrame de transacciones (modo lazy)...")
    tx = build_exploded(spark, categories, product_category).cache()

    con = sqlite3.connect(str(DB_PATH))

    # 1. Resumen global
    print("Calculando métricas globales...")
    save(tx.agg(
        F.count("product_id").alias("total_units"),
        F.countDistinct("customer_id").alias("total_clients"),
        F.countDistinct("product_id").alias("total_products"),
        F.countDistinct("category_name").alias("total_categories"),
        F.countDistinct(
            F.concat_ws("|", "date", "store_id", "customer_id")
        ).alias("total_transactions"),
    ), "global_metrics", con)

    # 2. Top 100 productos
    print("Top productos...")
    save(tx.groupBy("product_id")
          .agg(F.count("product_id").alias("total_units"))
          .orderBy(F.desc("total_units"))
          .limit(100),
         "top_products", con)

    # 3. Top 100 clientes
    print("Top clientes...")
    save(tx.groupBy("customer_id")
          .agg(F.count("product_id").alias("total_units"))
          .orderBy(F.desc("total_units"))
          .limit(100),
         "top_clients", con)

    # 4. Categorías
    print("Categorías...")
    save(tx.groupBy("category_name")
          .agg(
              F.count("product_id").alias("total_units"),
              F.countDistinct(
                  F.concat_ws("|", "date", "store_id", "customer_id")
              ).alias("transactions"),
          )
          .orderBy(F.desc("total_units")),
         "category_stats", con)

    # 5. Serie de tiempo diaria por tienda
    print("Serie de tiempo...")
    save(
        tx.groupBy("date", "store_id")
          .agg(
              F.count("product_id").alias("total_units"),
              F.countDistinct(
                  F.concat_ws("|", "customer_id")
              ).alias("total_transactions"),
          )
          .orderBy("date", "store_id"),
        "daily_sales", con
    )

    # 6. Días pico (weekday × month)
    print("Días pico...")
    save(
        tx.withColumn("weekday", F.dayofweek("date").cast("string"))
          .withColumn("month",   F.lpad(F.month("date").cast("string"), 2, "0"))
          .groupBy("weekday", "month")
          .agg(
              F.count("product_id").alias("total_units"),
              F.countDistinct(
                  F.concat_ws("|", "date", "store_id", "customer_id")
              ).alias("total_transactions"),
          ),
        "peak_days", con
    )

    # 7. Features por cliente (para heatmap y boxplot)
    print("Features por cliente...")
    save(
        tx.groupBy("customer_id")
          .agg(
              F.countDistinct(
                  F.concat_ws("|", "date", "store_id")
              ).alias("frequency"),
              F.count("product_id").alias("total_volume"),
              F.countDistinct("product_id").alias("distinct_products"),
              F.countDistinct("category_id").alias("distinct_categories"),
              F.count("product_id").alias("total_items"),
          ),
        "features_cliente", con
    )

    # 8. Cliente × categoría (para boxplot)
    print("Cliente × categoría...")
    save(
        tx.filter(F.col("category_name").isNotNull())
          .groupBy("customer_id", "category_name")
          .agg(F.count("product_id").alias("total_units")),
        "customer_category", con
    )

    con.close()
    spark.stop()
    print("\nETL completado. DB en:", DB_PATH)


if __name__ == "__main__":
    run()
