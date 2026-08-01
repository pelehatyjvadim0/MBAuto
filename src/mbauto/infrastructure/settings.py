"""Runtime settings stored outside the source tree."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any


def user_data_directory() -> Path:
    """Return MBAuto's platform-appropriate local user-data directory."""
    override = os.environ.get("MBAUTO_DATA_DIR")
    if override:
        return Path(override).expanduser()

    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        return base / "MBAuto"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "MBAuto"

    base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "mbauto"


def settings_path() -> Path:
    return user_data_directory() / "settings.json"


def load_settings() -> dict[str, Any]:
    path = settings_path()
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as stream:
        data = json.load(stream)
    if not isinstance(data, dict):
        raise ValueError("MBAuto settings must contain a JSON object")
    return data


def save_settings(data: dict[str, Any]) -> None:
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(".tmp")
    with temporary_path.open("w", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
    temporary_path.replace(path)
