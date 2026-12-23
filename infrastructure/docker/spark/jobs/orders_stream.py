"""Spark Structured Streaming: Kafka -> Iceberg (availableNow)."""

import sys

sys.path.insert(0, "/opt/spark-jobs")

from pyspark.sql.functions import col, from_json, to_timestamp
from pyspark.sql.types import DoubleType, StringType, StructField, StructType

from spark_session import get_spark

spark = get_spark("orders-stream")
spark.sparkContext.setLogLevel("WARN")

schema = StructType([
    StructField("order_id", StringType()),
    StructField("customer_id", StringType()),
    StructField("total", DoubleType()),
    StructField("status", StringType()),
    StructField("ts", StringType()),
])

raw = (
    spark.readStream
    .format("kafka")
    .option("kafka.bootstrap.servers", "kafka:9092")
    .option("subscribe", "orders")
    .option("startingOffsets", "earliest")
    .option("failOnDataLoss", "false")
    .load()
)

parsed = (
    raw
    .select(from_json(col("value").cast("string"), schema).alias("e"))
    .filter(col("e.order_id").isNotNull())
    .select("e.*")
)

events = parsed.withColumn("ts", to_timestamp(col("ts")))

print("Starting streaming query (availableNow)...")

query = (
    events.writeStream
    .format("iceberg")
    .outputMode("append")
    .option("checkpointLocation", "s3a://checkpoints/orders_raw")
    .trigger(availableNow=True)
    .toTable("shop.db.orders")
)

query.awaitTermination()
print("Stream finished. Data is in shop.db.orders")