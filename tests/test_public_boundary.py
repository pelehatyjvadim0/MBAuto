from __future__ import annotations

import subprocess
from pathlib import Path, PurePosixPath

from mbauto.public_boundary import find_content_violations

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_ROOTS = {
    "app",
    "every month docs",
    "qr_collector",
    "sklad_data",
}
FORBIDDEN_FILES = {
    "exc_generator_wahelp.py",
    "info.py",
    "launcher.py",
    "main.py",
    "requirements.txt",
    "settings.json",
    "syncmark_create_table.py",
}
OFFICE_SUFFIXES = {".doc", ".docx", ".ods", ".odt", ".pdf", ".xls", ".xlsx"}
ALLOWED_OFFICE_FILES = {
    PurePosixPath("tests/fixtures/synthetic_tnved_reference.xlsx"),
}


def _tracked_paths() -> set[PurePosixPath]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=REPOSITORY_ROOT,
        check=True,
        capture_output=True,
    )
    return {
        PurePosixPath(raw_path.decode("utf-8"))
        for raw_path in result.stdout.split(b"\0")
        if raw_path
    }


def test_public_tree_contains_only_reviewed_paths() -> None:
    tracked_paths = _tracked_paths()

    forbidden = {
        path
        for path in tracked_paths
        if path.parts[0] in FORBIDDEN_ROOTS
        or path.as_posix() in FORBIDDEN_FILES
        or (path.suffix.lower() in OFFICE_SUFFIXES and path not in ALLOWED_OFFICE_FILES)
    }

    assert forbidden == set(), "Forbidden tracked paths:\n" + "\n".join(
        sorted(path.as_posix() for path in forbidden)
    )


def test_content_scan_rejects_secret_like_values_without_recording_one() -> None:
    synthetic_token = "sk-" + "a" * 32

    violations = find_content_violations(
        {PurePosixPath("unsafe.env"): f"MBAUTO_AI_API_KEY={synthetic_token}\n".encode()}
    )

    assert violations == ["unsafe.env: OpenAI-style API token"]
