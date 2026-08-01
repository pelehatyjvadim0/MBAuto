import math
import time
from pathlib import Path

import pandas as pd


def _to_number(value: object) -> float:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return 0.0
    text = str(value).replace(",", ".").strip()
    if not text:
        return 0.0
    try:
        return float(text)
    except (TypeError, ValueError):
        return 0.0


def compute_summary(path: str | Path) -> dict[str, float]:
    started_at = time.perf_counter()
    catalog = pd.read_excel(path, engine="calamine")
    total_qty = 0
    total_price = 0.0
    for _, row in catalog.iterrows():
        quantity = int(_to_number(row.get("Количество")))
        total_qty += quantity
        total_price += quantity * _to_number(row.get("Цена"))

    return {
        "total_qty": total_qty,
        "total_price": round(total_price, 2),
        "elapsed": round(time.perf_counter() - started_at, 3),
    }
