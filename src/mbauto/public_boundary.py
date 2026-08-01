"""Public repository path and content boundary checks."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from pathlib import PurePosixPath

FORBIDDEN_ROOTS = {
    "app",
    "every month docs",
    "qr_collector",
    "sklad_data",
}
FORBIDDEN_FILES = {
    ".env",
    "exc_generator_wahelp.py",
    "info.py",
    "launcher.py",
    "main.py",
    "requirements.txt",
    "settings.json",
    "syncmark_create_table.py",
}
FORBIDDEN_SUFFIXES = {
    ".db",
    ".doc",
    ".docx",
    ".key",
    ".ods",
    ".odt",
    ".pdf",
    ".pem",
    ".sqlite",
    ".sqlite3",
    ".xls",
    ".xlsx",
}
ALLOWED_BINARY_PATHS = {
    PurePosixPath("tests/fixtures/synthetic_tnved_reference.xlsx"),
}
SECRET_PATTERNS = (
    ("private key material", re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("OpenAI-style API token", re.compile(rb"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("GitHub-style access token", re.compile(rb"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("AWS access key", re.compile(rb"\bAKIA[0-9A-Z]{16}\b")),
    (
        "credential-bearing database URL",
        re.compile(
            rb"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?)://[^/\s:@]+:[^/\s@]+@"
        ),
    ),
    (
        "absolute user-home path",
        re.compile(
            rb"(?:[A-Za-z]:\\" + b"Users" + rb"\\|/" + b"Users/|/" + rb"home/)[^/\s]+"
        ),
    ),
)


def find_path_violations(paths: Iterable[PurePosixPath]) -> list[str]:
    """Return forbidden tracked paths without reading their contents."""
    violations: list[str] = []
    for path in paths:
        if (
            path.parts[0] in FORBIDDEN_ROOTS
            or path.as_posix() in FORBIDDEN_FILES
            or (path.suffix.lower() in FORBIDDEN_SUFFIXES and path not in ALLOWED_BINARY_PATHS)
        ):
            violations.append(path.as_posix())
    return sorted(violations)


def find_content_violations(files: Mapping[PurePosixPath, bytes]) -> list[str]:
    """Return locations and rule names, never matching secret values."""
    violations: list[str] = []
    for path, content in files.items():
        if b"\0" in content:
            continue
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(content):
                violations.append(f"{path.as_posix()}: {label}")
    return sorted(violations)
