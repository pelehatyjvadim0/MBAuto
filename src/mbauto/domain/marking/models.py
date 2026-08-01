"""Domain helpers for safe marking preparation."""

import math
import re
from collections.abc import Mapping

import pandas as pd

CANONICAL_COLUMNS = (
    "Описание",
    "Состав",
    "Артикул",
    "Размер",
    "Цвет",
    "Количество",
    "Цена",
    "Бренд",
)

MARKING_COLUMNS = (
    "Полное наименование товара",
    "Модель - Тип",
    "Модель",
    "Товарный знак",
    "Вид одежды",
    "Цвет",
    "Размер одежды - Тип",
    "Размер одежды",
    "Состав",
    "Код ТНВЭД",
    "Количество",
    "Вид товара",
)


def text_or_default(value: object, default: str) -> str:
    """Return a stripped string, replacing missing values with a safe default."""
    if value is None or (pd.api.types.is_scalar(value) and bool(pd.isna(value))):
        return default
    text = str(value).strip()
    return text or default


def primary_material(composition: object) -> str | None:
    """Extract the material with the largest percentage from a composition string."""
    text = text_or_default(composition, "")
    text = re.sub(r"(?<=\d),(?=\d)", ".", text)
    candidates: list[tuple[float, str]] = []
    for segment in re.split(r"[,;]", text):
        percent = re.search(r"\d+(?:[.,]\d+)?\s*%", segment)
        if percent is None:
            continue
        material = (segment[: percent.start()] + segment[percent.end() :]).strip(" -").lower()
        if material:
            candidates.append((float(percent.group().rstrip("%").replace(",", ".")), material))
    if not candidates:
        return None
    return max(candidates, key=lambda candidate: candidate[0])[1]


def normalized_material_mapping(mapping: Mapping[str, str] | None) -> dict[str, str]:
    """Normalize user-provided material aliases without retaining source data."""
    return {
        source.strip().lower(): target.strip().lower()
        for source, target in (mapping or {}).items()
        if source.strip() and target.strip()
    }


def product_type(description: object) -> str:
    """Use the first word of the description as the generic product type."""
    return text_or_default(description, "Не указан").split()[0]


def parse_size_color(value: object) -> tuple[str, str]:
    """Split a 1C size/color field while keeping an absent color explicit."""
    text = text_or_default(value, "")
    parts = [part.strip() for part in text.split(",") if part.strip()]
    if not parts:
        return "", "Не указан"
    if len(parts) == 1:
        return parts[0], "Не указан"
    return parts[0], parts[1]


def safe_quantity(value: object) -> int:
    """Convert a quantity to a non-negative integer; invalid values become ``1``."""
    try:
        number = float(text_or_default(value, "1").replace(",", "."))
        if not math.isfinite(number):
            return 1
        return max(int(number), 0)
    except (OverflowError, TypeError, ValueError):
        return 1
