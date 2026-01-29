import os
import pandas as pd

from extract import extract_with_requests, extract_with_wget, extract_with_curl_subprocess
from transform import transform_with_pyspark
from load import (
    save_transformed_csv_encrypted,
    load_to_mysql_encrypted_rows,
    read_from_mysql_decrypted,
)
from visualize import plot_scatter, plot_histogram, plot_boxplots
from security import load_or_create_keys, CryptoMethod

URL = "https://raw.githubusercontent.com/jbrownlee/Datasets/master/iris.csv"

INPUT_DIR = "Input"
OUTPUT_DIR = "Output"

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "Passw0rd")
DB_NAME = os.getenv("MYSQL_DB", "flora_db")
TABLE_NAME = os.getenv("MYSQL_TABLE", "iris_setosa_enc")


CRYPTO_METHOD: CryptoMethod = "AES_GCM"


def main():
    keys = load_or_create_keys("keys")

    # 1) Extract: pick ONE method to download the CSV
    extracted_path = extract_with_requests(URL, INPUT_DIR)
    # extracted_path = extract_with_wget(URL, INPUT_DIR)
    # extracted_path = extract_with_curl_subprocess(URL, INPUT_DIR)

    print(f"\nExtracted to: {extracted_path}")

    # 2) Transform (PySpark): filter Iris-setosa
    spark_df = transform_with_pyspark(extracted_path)

    #Convert to pandas for easier MySQL insert + matplotlib plotting
    df_pandas = spark_df.toPandas()
    print("Rows after filter:", len(df_pandas))

    # 3) Load: encrypted CSV at rest 
    encrypted_csv_path = save_transformed_csv_encrypted(
        df_pandas, OUTPUT_DIR, URL, CRYPTO_METHOD, keys
    )
    print(f"Encrypted transformed CSV saved at: {encrypted_csv_path}")

    # 4) Load: MySQL encrypted rows (auto-create DB + overwrite table each run) 
    load_to_mysql_encrypted_rows(
        df_pandas=df_pandas,
        mysql_host=MYSQL_HOST,
        mysql_user=MYSQL_USER,
        mysql_password=MYSQL_PASSWORD,
        db_name=DB_NAME,
        table_name=TABLE_NAME,
        method=CRYPTO_METHOD,
        keys=keys
    )
    print(f"Encrypted data loaded into MySQL: {DB_NAME}.{TABLE_NAME}")

    # 5) Read from DB + decrypt for visualizations 
    plots = read_from_mysql_decrypted(
        mysql_host=MYSQL_HOST,
        mysql_user=MYSQL_USER,
        mysql_password=MYSQL_PASSWORD,
        db_name=DB_NAME,
        table_name=TABLE_NAME,
        keys=keys
    )

    numeric_cols = ["sepal_length", "sepal_width", "petal_length", "petal_width"]
    for c in numeric_cols:
        plots[c] = pd.to_numeric(plots[c], errors="coerce")

    # 6) Visualize (3 required plots)
    plot_scatter(plots)
    plot_histogram(plots)
    plot_boxplots(plots)


if __name__ == "__main__":
    main()
