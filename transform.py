from pyspark.sql import SparkSession
from pyspark.sql.functions import col

COLUMN_NAMES = ["sepal_length", "sepal_width", "petal_length", "petal_width", "species"]


def transform_with_pyspark(input_csv_path: str):
    spark = SparkSession.builder.appName("ETL_Iris_Transform").getOrCreate()
    # Source file has no header -> assign column names ourselves
    df = (
        spark.read
        .option("header", "false")
        .option("inferSchema", "true")
        .csv(input_csv_path)
        .toDF(*COLUMN_NAMES)
    )

    setosa_df = df.filter(col("species") == "Iris-setosa")
    return setosa_df
