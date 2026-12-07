"""Kora Goods lab shop runner.

The shop itself lives in backend/app/shop.py so the same code serves both the isolated lab and the
public demo mounted at /shop on the Viona server.

    python labshop/app.py            # serves on http://0.0.0.0:9000 (set SHOP_PORT to change)
Needs only: pip install fastapi uvicorn python-multipart
"""
import os
import sys
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from app.shop import create_shop  # noqa: E402

app = create_shop(base="", expose_log=True)

if __name__ == "__main__":
    uvicorn.run(app, host=os.environ.get("SHOP_HOST", "0.0.0.0"), port=int(os.environ.get("SHOP_PORT", "9000")), log_level="warning")
