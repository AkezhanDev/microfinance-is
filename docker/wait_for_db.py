"""Waits until PostgreSQL accepts connections (used when the container starts)."""
import os
import sys
import time

import psycopg

params = dict(
    dbname=os.environ.get("POSTGRES_DB", "microfinance"),
    user=os.environ.get("POSTGRES_USER", "microfinance"),
    password=os.environ.get("POSTGRES_PASSWORD", "microfinance"),
    host=os.environ.get("POSTGRES_HOST", "127.0.0.1"),
    port=os.environ.get("POSTGRES_PORT", "5432"),
)
for attempt in range(60):
    try:
        psycopg.connect(**params, connect_timeout=3).close()
        print("Database is ready.")
        sys.exit(0)
    except psycopg.OperationalError as exc:
        print(f"Waiting for the database ({attempt + 1}/60): {str(exc).splitlines()[0]}")
        time.sleep(2)
print("The database did not start in 2 minutes.")
sys.exit(1)
