"""Initialize Iceberg namespace and table via REST catalog."""

import sys

sys.path.insert(0, "/opt/spark-jobs")

from spark_session import get_spark

spark = get_spark("init-catalog")
spark.sparkContext.setLogLevel("WARN")

print("Creating namespace shop.db ...")
spark.sql("CREATE NAMESPACE IF NOT EXISTS shop.db")

print("Creating table shop.db.orders ...")
spark.sql("""
CREATE TABLE IF NOT EXISTS shop.db.orders (
    order_id     STRING,
    customer_id  STRING,
    total        DOUBLE,
    status       STRING,
    ts           TIMESTAMP
)
USING iceberg
PARTITIONED BY (days(ts), status)
""")

print("Tables in shop.db:")
spark.sql("SHOW TABLES IN shop.db").show(truncate=False)
print("Catalog initialized.")
