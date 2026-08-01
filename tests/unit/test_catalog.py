import pytest

from mbauto.application.catalog import build_catalog_rows


def test_catalog_expands_sizes_to_quantity_rows() -> None:
    rows = build_catalog_rows([{"Артикул": "DEMO-01", "Размеры": "S:2,M:1"}])

    assert [(row["Размер"], row["Количество"]) for row in rows] == [("S", 2), ("M", 1)]


def test_catalog_rejects_an_invalid_size_quantity() -> None:
    with pytest.raises(ValueError, match="Неверный формат: S:two"):
        build_catalog_rows([{"Артикул": "DEMO-01", "Размеры": "S:two"}])
