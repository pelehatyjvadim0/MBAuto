from pathlib import Path

import pandas as pd

from mbauto.application.marking import normalize_source_dataframe, prepare_marking
from mbauto.domain.marking.models import primary_material


def test_normalize_ai_source_uses_canonical_russian_columns() -> None:
    source = pd.DataFrame(
        [{"Описание": "Демо-футболка базовая", "Состав": "100% хлопок"}]
    )

    normalized = normalize_source_dataframe(source, source_mode="ai", mapping={})

    assert normalized.to_dict("records") == [
        {
            "Описание": "Демо-футболка базовая",
            "Состав": "100% хлопок",
            "Артикул": "",
            "Размер": "",
            "Цвет": "Не указан",
            "Количество": 1,
            "Цена": 0,
            "Бренд": "не найден",
        }
    ]


def test_normalize_ai_source_replaces_pd_na_with_defaults() -> None:
    source = pd.DataFrame(
        [
            {
                "Описание": "Демо-футболка базовая",
                "Состав": "100% хлопок",
                "Бренд": pd.NA,
            }
        ]
    )

    normalized = normalize_source_dataframe(source, source_mode="ai", mapping={})

    assert str(normalized.loc[0, "Бренд"]) == "не найден"


def test_normalize_1c_source_uses_selected_columns() -> None:
    source = pd.DataFrame(
        [
            {
                "Наименование": "Демо-пальто базовое",
                "Материал": "80% шерсть, 20% полиамид",
                "Код модели": "DEMO-02",
                "Вариант": "L, Серый",
                "Остаток": "3",
                "Розничная цена": 3500,
                "Торговая марка": "Демо",
            }
        ]
    )
    mapping = {
        "description": "Наименование",
        "composition": "Материал",
        "article": "Код модели",
        "size_color": "Вариант",
        "quantity": "Остаток",
        "price": "Розничная цена",
        "brand": "Торговая марка",
    }

    normalized = normalize_source_dataframe(source, source_mode="1C", mapping=mapping)

    assert normalized.to_dict("records") == [
        {
            "Описание": "Демо-пальто базовое",
            "Состав": "80% шерсть, 20% полиамид",
            "Артикул": "DEMO-02",
            "Размер": "L",
            "Цвет": "Серый",
            "Количество": "3",
            "Цена": 3500,
            "Бренд": "Демо",
        }
    ]


def test_prepare_marking_resolves_a_mapped_material() -> None:
    source = pd.DataFrame(
        [
            {
                "Описание": "Демо-пальто базовое",
                "Состав": "100% искусственный материал",
                "Артикул": "DEMO-03",
                "Размер": "L",
                "Цвет": "Серый",
                "Количество": 1,
                "Цена": 3500,
                "Бренд": "Демо",
            }
        ]
    )
    reference = pd.DataFrame(
        [
            {
                "Вид одежды": "Демо-пальто",
                "Состав": "100% синтетика",
                "Код ТНВЭД": "SYN-COAT-01",
            }
        ]
    )

    prepared = prepare_marking(
        source,
        reference,
        material_mapping={"искусственный материал": "синтетика"},
    )

    assert prepared.loc[0, "Код ТНВЭД"] == "SYN-COAT-01"


def test_prepare_marking_uses_tracked_synthetic_reference_workbook() -> None:
    source = pd.DataFrame(
        [
            {
                "Описание": "Демо-пальто базовое",
                "Состав": "100% синтетика",
                "Артикул": "DEMO-04",
                "Размер": "M",
                "Цвет": "Серый",
                "Количество": 1,
                "Цена": 3500,
                "Бренд": "Демо",
            }
        ]
    )
    fixture = Path(__file__).parents[1] / "fixtures" / "synthetic_tnved_reference.xlsx"
    reference = pd.read_excel(fixture, engine="calamine")

    prepared = prepare_marking(source, reference, material_mapping={})

    assert prepared.loc[0, "Код ТНВЭД"] == "SYN-COAT-01"


def test_prepare_marking_marks_unresolved_material() -> None:
    source = pd.DataFrame(
        [
            {
                "Описание": "Демо-футболка базовая",
                "Состав": "100% неизвестный материал",
                "Артикул": "DEMO-01",
                "Размер": "M",
                "Цвет": "Синий",
                "Количество": 2,
                "Цена": 1200,
                "Бренд": "Демо",
            }
        ]
    )
    reference = pd.DataFrame(
        [
            {
                "Вид одежды": "Демо-футболка",
                "Состав": "100% хлопок",
                "Код ТНВЭД": "SYN-TEE-01",
            }
        ]
    )

    prepared = prepare_marking(source, reference, material_mapping={})

    assert prepared.loc[0, "Код ТНВЭД"] == "не найден"


def test_primary_material_prefers_largest_decimal_percentage() -> None:
    assert primary_material("49,5% полиэстер; 50,5% хлопок") == "хлопок"


def test_primary_material_splits_unspaced_composition_entries() -> None:
    assert primary_material("80% шерсть,20% полиамид") == "шерсть"


def test_prepare_marking_matches_unspaced_composition_entries() -> None:
    source = pd.DataFrame(
        [
            {
                "Описание": "Демо-пальто базовое",
                "Состав": "80% шерсть,20% полиамид",
                "Артикул": "DEMO-06",
                "Размер": "M",
                "Цвет": "Серый",
                "Количество": 1,
                "Цена": 3500,
                "Бренд": "Демо",
            }
        ]
    )
    reference = pd.DataFrame(
        [
            {
                "Вид одежды": "Демо-пальто",
                "Состав": "100% шерсть",
                "Код ТНВЭД": "SYN-COAT-01",
            }
        ]
    )

    prepared = prepare_marking(source, reference, material_mapping={})

    assert prepared.loc[0, "Код ТНВЭД"] == "SYN-COAT-01"


def test_prepare_marking_uses_safe_default_for_infinite_quantity() -> None:
    source = pd.DataFrame(
        [
            {
                "Описание": "Демо-пальто базовое",
                "Состав": "100% синтетика",
                "Артикул": "DEMO-05",
                "Размер": "M",
                "Цвет": "Серый",
                "Количество": float("inf"),
                "Цена": 3500,
                "Бренд": "Демо",
            }
        ]
    )
    reference = pd.DataFrame(
        [
            {
                "Вид одежды": "Демо-пальто",
                "Состав": "100% синтетика",
                "Код ТНВЭД": "SYN-COAT-01",
            }
        ]
    )

    prepared = prepare_marking(source, reference, material_mapping={})

    assert prepared.loc[0, "Количество"] == 1
