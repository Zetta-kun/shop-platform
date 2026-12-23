"""Shared SparkSession factory with Iceberg REST catalog + S3A config."""

from pyspark.sql import SparkSession


def get_spark(app_name: str) -> SparkSession:
    return (
        SparkSession.builder
        .appName(app_name)
        .config(
            "spark.sql.extensions",
            "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions",
        )
        .config("spark.sql.catalog.shop", "org.apache.iceberg.spark.SparkCatalog")
        .config("spark.sql.catalog.shop.type", "rest")
        .config("spark.sql.catalog.shop.uri", "http://iceberg-rest:8181")
        .config("spark.sql.catalog.shop.warehouse", "s3://warehouse/")
        .config("spark.sql.catalog.shop.io-impl", "org.apache.iceberg.aws.s3.S3FileIO")
        .config("spark.sql.catalog.shop.s3.endpoint", "http://minio:9000")
        .config("spark.sql.catalog.shop.s3.access-key-id", "minio")
        .config("spark.sql.catalog.shop.s3.secret-access-key", "minio123")
        .config("spark.sql.catalog.shop.s3.path-style-access", "true")
        .config("spark.sql.catalog.shop.s3.region", "us-east-1")
        .config("spark.sql.catalog.shop.client.region", "us-east-1")  
        .config("spark.executorEnv.AWS_REGION", "us-east-1")         
        .config("spark.driverEnv.AWS_REGION", "us-east-1")           
        .config("spark.hadoop.fs.s3a.endpoint", "http://minio:9000")
        .config("spark.hadoop.fs.s3a.access.key", "minio")
        .config("spark.hadoop.fs.s3a.secret.key", "minio123")
        .config("spark.hadoop.fs.s3a.path.style.access", "true")
        .config("spark.hadoop.fs.s3a.connection.ssl.enabled", "false")
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
        .getOrCreate()
    )