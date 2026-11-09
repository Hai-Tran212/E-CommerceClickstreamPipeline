"""Local OSS Spark/Delta session; remote notebooks supply their existing spark."""

import os
import sys

from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession


def configure_session(spark):
    spark.conf.set("spark.sql.session.timeZone", "UTC")
    spark.conf.set("spark.sql.ansi.enabled", "true")
    spark.conf.set("spark.sql.decimalOperations.allowPrecisionLoss", "false")
    return spark


def local_session(master="local[2]"):
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    builder = (
        SparkSession.builder.master(master)
        .appName("ecommerce-phase2")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog",
        )
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.databricks.delta.snapshotPartitions", "2")
        .config("spark.ui.enabled", "false")
    )
    spark = configure_session(configure_spark_with_delta_pip(builder).getOrCreate())
    spark.sparkContext.setLogLevel("WARN")
    return spark
