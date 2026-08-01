"""Use cases for preparing a safe, synthetic marking workbook."""

from collections.abc import Mapping

import pandas as pd

from mbauto.domain.marking.models import (
    CANONICAL_COLUMNS,
    MARKING_COLUMNS,
    normalized_material_mapping,
    parse_size_color,
    primary_material,
    product_type,
    safe_quantity,
    text_or_default,
)


def normalize_source_dataframe(
    frame: pd.DataFrame,
    source_mode: str,
    mapping: Mapping[str, str] | None,
) -> pd.DataFrame:
    """Normalize an AI or 1C source workbook into the canonical column set."""
    mode = source_mode.strip().lower()
    if mode == "1c":
        return _normalize_1c(frame, mapping or {})
    if mode != "ai":
        raise ValueError(f"Неподдерживаемый источник: {source_mode}")
    missing = [column for column in ("Описание", "Состав") if column not in frame.columns]
    if missing:
        raise ValueError(f"Во входном файле отсутствуют обязательные колонки: {', '.join(missing)}")

    defaults: dict[str, object] = {
        "Артикул": "",
        "Размер": "",
        "Цвет": "Не указан",
        "Количество": 1,
        "Цена": 0,
        "Бренд": "не найден",
    }
    normalized = frame.copy().dropna(how="all")
    for column, default in defaults.items():
        if column not in normalized.columns:
            normalized[column] = default
        else:
            normalized[column] = normalized[column].fillna(default)
    return normalized.loc[:, CANONICAL_COLUMNS].reset_index(drop=True)


def _normalize_1c(frame: pd.DataFrame, mapping: Mapping[str, str]) -> pd.DataFrame:
    required_mapping = {
        "Описание": "description",
        "Состав": "composition",
        "Артикул": "article",
        "Количество": "quantity",
        "Размер/Цвет": "size_color",
    }
    missing_mapping = [label for label, key in required_mapping.items() if not mapping.get(key)]
    if missing_mapping:
        raise ValueError(f"Не заполнен маппинг колонок 1C: {', '.join(missing_mapping)}")

    missing_columns = [
        str(mapping[key]) for key in required_mapping.values() if mapping[key] not in frame.columns
    ]
    if missing_columns:
        raise ValueError(f"В файле 1C отсутствуют выбранные колонки: {', '.join(missing_columns)}")

    parsed_size_color = frame[mapping["size_color"]].map(parse_size_color)
    normalized = pd.DataFrame(
        {
            "Описание": frame[mapping["description"]],
            "Состав": frame[mapping["composition"]],
            "Артикул": frame[mapping["article"]],
            "Размер": parsed_size_color.map(lambda item: item[0]),
            "Цвет": parsed_size_color.map(lambda item: item[1]),
            "Количество": frame[mapping["quantity"]],
            "Цена": frame[mapping["price"]]
            if mapping.get("price") in frame.columns
            else 0,
            "Бренд": frame[mapping["brand"]]
            if mapping.get("brand") in frame.columns
            else "не найден",
        }
    )
    return normalized.dropna(how="all").loc[:, CANONICAL_COLUMNS].reset_index(drop=True)


def _resolve_tnved(
    product: str,
    composition: object,
    reference: pd.DataFrame,
    material_mapping: Mapping[str, str] | None,
) -> str:
    material = primary_material(composition)
    if material is None:
        return "не найден"
    material = normalized_material_mapping(material_mapping).get(material, material)

    required_columns = {"Вид одежды", "Состав", "Код ТНВЭД"}
    if not required_columns.issubset(reference.columns):
        raise ValueError("В справочнике отсутствуют обязательные колонки")

    for _, row in reference.iterrows():
        if text_or_default(row["Вид одежды"], "").casefold() != product.casefold():
            continue
        if primary_material(row["Состав"]) == material:
            return text_or_default(row["Код ТНВЭД"], "не найден")
    return "не найден"


def prepare_marking(
    frame: pd.DataFrame,
    reference: pd.DataFrame,
    material_mapping: Mapping[str, str] | None,
) -> pd.DataFrame:
    """Prepare marking rows and resolve their classification from a supplied reference."""
    missing = [column for column in CANONICAL_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(f"Во входном файле отсутствуют обязательные колонки: {', '.join(missing)}")

    rows: list[dict[str, object]] = []
    for _, row in frame.dropna(how="all").iterrows():
        kind = product_type(row["Описание"])
        article = text_or_default(row["Артикул"], "")
        size = text_or_default(row["Размер"], "")
        color = text_or_default(row["Цвет"], "Не указан")
        rows.append(
            {
                "Полное наименование товара": " ".join(
                    value for value in (kind, article, size, color) if value
                ),
                "Модель - Тип": "Артикул",
                "Модель": article,
                "Товарный знак": text_or_default(row["Бренд"], "не найден"),
                "Вид одежды": kind,
                "Цвет": color,
                "Размер одежды - Тип": "Международный",
                "Размер одежды": size,
                "Состав": text_or_default(row["Состав"], ""),
                "Код ТНВЭД": _resolve_tnved(kind, row["Состав"], reference, material_mapping),
                "Количество": safe_quantity(row["Количество"]),
                "Вид товара": kind,
            }
        )
    return pd.DataFrame(rows, columns=MARKING_COLUMNS)
