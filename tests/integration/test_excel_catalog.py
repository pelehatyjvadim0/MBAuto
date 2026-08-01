import pandas as pd

from mbauto.infrastructure.excel import write_catalog


def test_write_catalog_keeps_russian_workbook_columns(tmp_path) -> None:
    output = tmp_path / "synthetic_catalog.xlsx"
    rows = [
        {
            "Описание": "Демонстрационная футболка",
            "Артикул": "DEMO-01",
            "Размер": "S",
            "Состав": "Хлопок 100%",
            "Цвет": "Синий",
            "Количество": 2,
            "Цена": 1200.0,
            "Коллекция": "Демо",
            "Бренд": "MBAuto",
        }
    ]

    write_catalog(rows, output)

    workbook = pd.read_excel(output, engine="calamine")
    assert list(workbook.columns) == [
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
    assert workbook.to_dict("records") == rows
