"""
Segmentación de Clientes — K-Means (PySpark MLlib)
Lee features_cliente desde SQLite, entrena K-Means con k=4,
persiste cluster_segments y cluster_summary en la misma DB.
"""

import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH      = PROJECT_ROOT / "data" / "supermarket.db"

os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.ml.feature import VectorAssembler, StandardScaler
from pyspark.ml.clustering import KMeans
from pyspark.ml.evaluation import ClusteringEvaluator
import sqlite3
import pandas as pd


FEATURE_COLS = ["frequency", "total_volume", "distinct_products", "distinct_categories"]
K = 4


def create_spark():
    return (
        SparkSession.builder
        .master("local[*]")
        .appName("SupermarketKMeans")
        .config("spark.driver.memory", "3g")
        .config("spark.sql.shuffle.partitions", "16")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )


def label_cluster(row):
    """Asigna etiqueta de negocio según el perfil del centroide."""
    freq  = row["avg_frequency"]
    vol   = row["avg_volume"]

    # Ordenar por volumen para asignar etiquetas consistentemente
    # Las etiquetas se asignan después de ordenar los clusters por avg_volume
    return row["cluster_id"]


def assign_labels(summary_df: pd.DataFrame) -> pd.DataFrame:
    """Asigna etiquetas de negocio ordenando por volumen promedio."""
    ordered = summary_df.sort_values("avg_volume").reset_index(drop=True)
    labels = [
        "Comprador Ocasional",
        "Comprador Regular",
        "Comprador Frecuente",
        "Comprador VIP / Institucional",
    ]
    ordered["cluster_label"] = labels
    return ordered.set_index("cluster_id").reindex(summary_df["cluster_id"]).reset_index()[
        ["cluster_id", "cluster_label",
         "count", "avg_frequency", "avg_volume",
         "avg_distinct_products", "avg_distinct_categories", "avg_basket_size"]
    ]


def run():
    print("=== K-Means: Segmentación de Clientes ===")

    con = sqlite3.connect(str(DB_PATH))
    features_pd = pd.read_sql("SELECT * FROM features_cliente", con)
    print(f"  Clientes cargados: {len(features_pd):,}")

    spark = create_spark()
    spark.sparkContext.setLogLevel("ERROR")

    df = spark.createDataFrame(features_pd)

    assembler = VectorAssembler(inputCols=FEATURE_COLS, outputCol="features_raw")
    scaler    = StandardScaler(inputCol="features_raw", outputCol="features",
                               withStd=True, withMean=True)
    kmeans    = KMeans(featuresCol="features", predictionCol="cluster_id",
                       k=K, seed=42, maxIter=30)

    assembled = assembler.transform(df)
    scaler_model = scaler.fit(assembled)
    scaled = scaler_model.transform(assembled)

    model = kmeans.fit(scaled)
    predictions = model.transform(scaled)

    evaluator = ClusteringEvaluator(featuresCol="features", predictionCol="cluster_id")
    silhouette = evaluator.evaluate(predictions)
    print(f"  Silhouette score: {silhouette:.4f}")

    # Tabla cluster_segments: un cliente → un cluster
    segments_pd = (
        predictions
        .select("customer_id", "cluster_id")
        .toPandas()
    )

    # Tabla cluster_summary: perfil de cada cluster
    summary_pd = (
        predictions
        .groupBy("cluster_id")
        .agg(
            F.count("customer_id").alias("count"),
            F.round(F.avg("frequency"),            2).alias("avg_frequency"),
            F.round(F.avg("total_volume"),         2).alias("avg_volume"),
            F.round(F.avg("distinct_products"),    2).alias("avg_distinct_products"),
            F.round(F.avg("distinct_categories"),  2).alias("avg_distinct_categories"),
            F.round(F.avg("total_items"),          2).alias("avg_basket_size"),
        )
        .orderBy("cluster_id")
        .toPandas()
    )

    for col in ["avg_frequency","avg_volume","avg_distinct_products",
                "avg_distinct_categories","avg_basket_size"]:
        summary_pd[col] = summary_pd[col].round(2)

    summary_pd = assign_labels(summary_pd)

    summary_pd["silhouette_score"] = round(silhouette, 4)

    segments_pd.to_sql("cluster_segments", con, if_exists="replace", index=False)
    summary_pd.to_sql("cluster_summary",   con, if_exists="replace", index=False)

    print(f"  ✓ cluster_segments: {len(segments_pd):,} filas")
    print(f"  ✓ cluster_summary:  {len(summary_pd)} clusters")
    print()
    print(summary_pd[["cluster_id","cluster_label","count",
                       "avg_frequency","avg_volume"]].to_string(index=False))

    con.close()
    spark.stop()
    print("\nK-Means completado.")


if __name__ == "__main__":
    run()
