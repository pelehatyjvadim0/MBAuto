from pathlib import Path

import pandas as pd

CATALOG_COLUMNS = [
    "Описание",
    "Артикул",
    "Размер",
    "Состав",
    "Цвет",
    "Количество",
    "Цена",
    "Коллекция",
    "Бренд",
]


def write_catalog(rows: list[dict], path: str | Path) -> None:
    catalog = pd.DataFrame(rows).reindex(columns=CATALOG_COLUMNS)
    with pd.ExcelWriter(path, engine="xlsxwriter") as writer:
        catalog.to_excel(writer, index=False)
