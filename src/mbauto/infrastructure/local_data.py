"""Small local-only stores used by auxiliary GUI workspaces."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mbauto.infrastructure.settings import user_data_directory


def local_data_path(filename: str) -> Path:
    if not filename or Path(filename).name != filename:
        raise ValueError("Local data filename must not contain a directory")
    return user_data_directory() / filename


def load_text(filename: str) -> str:
    path = local_data_path(filename)
    return path.read_text(encoding="utf-8") if path.exists() else ""


def save_text(filename: str, value: str) -> None:
    path = local_data_path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")


def load_json(filename: str, default: Any) -> Any:
    path = local_data_path(filename)
    if not path.exists():
        return default
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def save_json(filename: str, value: Any) -> None:
    path = local_data_path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
