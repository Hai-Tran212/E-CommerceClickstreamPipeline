import os
from dotenv import load_dotenv
import psycopg

load_dotenv(".env")
    
with psycopg.connect(
    host=os.environ["POSTGRES_HOST"],
    port=os.environ["POSTGRES_PORT"],
    dbname=os.environ["POSTGRES_DB"],
    user=os.environ["POSTGRES_USER"],
    password=os.environ["POSTGRES_PASSWORD"],
    connect_timeout=5
) as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT 1 AS CONNECTION_CHECK")
        result = cur.fetchone()
        cur.execute(
            "SELECT %s::integer + %s::integer AS total",
            (2, 3),
        )
        print(result)
        print(cur.fetchone())