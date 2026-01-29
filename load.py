import os
import json
from pathlib import Path
from urllib.parse import urlparse

import mysql.connector
import pandas as pd

from security import CryptoMethod, CryptoKeys, encrypt_bytes, decrypt_bytes


def _base_filename_from_url(url: str) -> str:
    return os.path.basename(urlparse(url).path)


def save_transformed_csv_plain(df_pandas: pd.DataFrame, output_dir: str, source_url: str) -> str:
    
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    original = _base_filename_from_url(source_url)
    out_name = f"transformed_{original}"
    out_path = os.path.join(output_dir, out_name)

    # overwrite each run
    df_pandas.to_csv(out_path, index=False)
    return out_path


def save_transformed_csv_encrypted(df_pandas: pd.DataFrame, output_dir: str, source_url: str,
                                  method: CryptoMethod, keys: CryptoKeys) -> str:
    """
    Encrypted-at-rest CSV file:
    - file name still follows transformed_<original>.csv
    - file content is encrypted token text (not human-readable CSV anymore)
    """
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    original = _base_filename_from_url(source_url)
    out_name = f"transformed_{original}"
    out_path = os.path.join(output_dir, out_name)

    # Convert dataframe to real CSV bytes, then encrypt it
    csv_bytes = df_pandas.to_csv(index=False).encode("utf-8")
    token = encrypt_bytes(method, csv_bytes, keys)

    # overwrite each run
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(token)

    return out_path


def read_transformed_csv_encrypted(path: str, method: CryptoMethod, keys: CryptoKeys) -> pd.DataFrame:
    with open(path, "r", encoding="utf-8") as f:
        token = f.read().strip()

    csv_bytes = decrypt_bytes(method, token, keys)
    # Pandas can read from bytes via an in-memory buffer
    from io import BytesIO
    return pd.read_csv(BytesIO(csv_bytes))


def load_to_mysql_encrypted_rows(
    df_pandas: pd.DataFrame,
    mysql_host: str,
    mysql_user: str,
    mysql_password: str,
    db_name: str,
    table_name: str,
    method: CryptoMethod,
    keys: CryptoKeys
) -> None:
    
    conn = mysql.connector.connect(
        host=mysql_host,
        user=mysql_user,
        password=mysql_password
    )
    cur = conn.cursor()

    # create DB if not exists
    cur.execute(f"CREATE DATABASE IF NOT EXISTS {db_name}")
    cur.execute(f"USE {db_name}")

    # overwrite table each run
    cur.execute(f"DROP TABLE IF EXISTS {table_name}")
    cur.execute(
        f"""
        CREATE TABLE {table_name} (
            id INT AUTO_INCREMENT PRIMARY KEY,
            enc_method VARCHAR(20) NOT NULL,
            enc_row LONGTEXT NOT NULL
        )
        """
    )

    # Insert encrypted JSON per row
    insert_sql = f"INSERT INTO {table_name} (enc_method, enc_row) VALUES (%s, %s)"
    for _, row in df_pandas.iterrows():
        row_json = row.to_json().encode("utf-8")
        token = encrypt_bytes(method, row_json, keys)
        cur.execute(insert_sql, (method, token))

    conn.commit()
    cur.close()
    conn.close()


def read_from_mysql_decrypted(
    mysql_host: str,
    mysql_user: str,
    mysql_password: str,
    db_name: str,
    table_name: str,
    keys: CryptoKeys
) -> pd.DataFrame:
    
    #Reads encrypted rows, decrypts them, returns a normal pandas DataFrame for plotting.
    
    conn = mysql.connector.connect(
        host=mysql_host,
        user=mysql_user,
        password=mysql_password,
        database=db_name
    )
    cur = conn.cursor()
    cur.execute(f"SELECT enc_method, enc_row FROM {table_name} ORDER BY id ASC")
    rows = cur.fetchall()
    cur.close()
    conn.close()

    decoded = []
    for enc_method, enc_row in rows:
        data = decrypt_bytes(enc_method, enc_row, keys)
        decoded.append(json.loads(data.decode("utf-8")))

    return pd.DataFrame(decoded)

'''
-- Sample SQL to verify encrypted rows in MySQL

USE flora_db;
SELECT id, enc_method, LEFT(enc_row, 80) AS preview
FROM iris_setosa_enc
LIMIT 20; 
'''
