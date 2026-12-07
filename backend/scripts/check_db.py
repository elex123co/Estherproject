"""Test the Postgres connection exactly as the app will make it, and print the real error if it fails.

    python scripts/check_db.py

Reads DATABASE_URL, or DB_HOST / DB_USER / DB_PASSWORD / DB_PORT / DB_NAME (the same settings the app reads).
The password is never printed.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import _database_conninfo  # noqa: E402

url = _database_conninfo()
if not url:
    sys.exit("No database is configured. Set DATABASE_URL, or DB_HOST, DB_USER and DB_PASSWORD.")

import psycopg  # noqa: E402
from psycopg.conninfo import conninfo_to_dict  # noqa: E402

info = conninfo_to_dict(url)
print(f"host={info.get('host')} port={info.get('port')} user={info.get('user')} dbname={info.get('dbname')} sslmode={info.get('sslmode')}")
try:
    with psycopg.connect(url, connect_timeout=15) as conn:
        row = conn.execute("select current_user, version()").fetchone()
        print("CONNECTED as", row[0])
        print(row[1][:80])
except Exception as exc:  # noqa: BLE001
    print("FAILED:", " ".join(str(exc).split()))
    sys.exit(1)
