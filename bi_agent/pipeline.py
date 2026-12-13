"""PySpark: read the raw file, separate bad rows, load the good ones into PostgreSQL."""
import csv
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

from . import db


def spark_session() -> SparkSession:
    return (SparkSession.builder.master("local[2]").appName("bi-agent")
            .config("spark.ui.enabled", "false")
            .config("spark.sql.shuffle.partitions", "4").getOrCreate())


def clean(raw: DataFrame) -> tuple[DataFrame, DataFrame]:
    """Returns (good rows, rejected rows with a reason)."""
    typed = raw.select(
        F.expr("try_cast(order_id as int)").alias("order_id"),
        F.expr("try_cast(order_date as date)").alias("order_date"),
        F.expr("try_cast(customer_id as int)").alias("customer_id"),
        F.trim("city").alias("city"),
        F.trim("product").alias("product"),
        F.trim("category").alias("category"),
        F.expr("try_cast(unit_price as decimal(10,2))").alias("unit_price"),
        F.expr("try_cast(quantity as int)").alias("quantity"),
    ).withColumn("row_no", F.monotonically_increasing_id())

    checked = typed.withColumn(
        "reason",
        F.when(F.col("order_id").isNull(), "bad order_id")
        .when(F.col("order_date").isNull(), "bad order_date")
        .when(F.col("customer_id").isNull(), "missing customer_id")
        .when(F.col("unit_price").isNull() | (F.col("unit_price") <= 0), "bad unit_price")
        .when(F.col("quantity").isNull() | (F.col("quantity") <= 0), "bad quantity")
        .when(F.coalesce(F.col("product"), F.lit("")) == "", "missing product"))

    # Among otherwise valid rows, only the first copy of an order_id is kept.
    first = Window.partitionBy("order_id", F.col("reason").isNull()).orderBy("row_no")
    checked = checked.withColumn(
        "reason",
        F.when(F.col("reason").isNull() & (F.row_number().over(first) > 1), "duplicate order_id")
        .otherwise(F.col("reason")))

    good = checked.filter(F.col("reason").isNull()).drop("reason", "row_no")
    rejected = checked.filter(F.col("reason").isNotNull()).drop("row_no")
    return good, rejected


def load(csv_path: str, rejects_path: str = "out/rejects.csv") -> dict:
    spark = spark_session()
    raw = spark.read.csv(csv_path, header=True)
    good, rejected = clean(raw)
    rows = [r.asDict() for r in good.collect()]      # fine for a small demo file
    bad = [r.asDict() for r in rejected.collect()]

    Path(rejects_path).parent.mkdir(parents=True, exist_ok=True)
    with open(rejects_path, "w", newline="") as f:
        if bad:
            out = csv.DictWriter(f, bad[0].keys())
            out.writeheader()
            out.writerows(bad)

    db.rebuild(rows)
    return {"read": len(rows) + len(bad), "loaded": len(rows), "rejected": len(bad)}
