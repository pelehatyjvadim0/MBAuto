"""Scan the tracked public tree or every commit reachable from HEAD."""

from __future__ import annotations

import argparse
import subprocess
from collections.abc import Iterable
from pathlib import Path, PurePosixPath

from mbauto.public_boundary import find_content_violations, find_path_violations

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def _run_git(*arguments: str) -> bytes:
    return subprocess.run(
        ["git", *arguments],
        cwd=REPOSITORY_ROOT,
        check=True,
        capture_output=True,
    ).stdout


def _paths_from_nul_output(output: bytes) -> list[PurePosixPath]:
    return [
        PurePosixPath(raw_path.decode("utf-8"))
        for raw_path in output.split(b"\0")
        if raw_path
    ]


def _working_tree_files(paths: Iterable[PurePosixPath]) -> dict[PurePosixPath, bytes]:
    return {
        path: (REPOSITORY_ROOT / path).read_bytes()
        for path in paths
        if (REPOSITORY_ROOT / path).is_file()
    }


def _revision_files(revision: str, paths: Iterable[PurePosixPath]) -> dict[PurePosixPath, bytes]:
    return {path: _run_git("show", f"{revision}:{path.as_posix()}") for path in paths}


def scan_working_tree() -> list[str]:
    paths = _paths_from_nul_output(_run_git("ls-files", "-z"))
    return find_path_violations(paths) + find_content_violations(_working_tree_files(paths))


def scan_history() -> list[str]:
    violations: list[str] = []
    commits = _run_git("rev-list", "HEAD").decode("ascii").splitlines()
    for commit in commits:
        paths = _paths_from_nul_output(_run_git("ls-tree", "-r", "-z", "--name-only", commit))
        commit_violations = find_path_violations(paths) + find_content_violations(
            _revision_files(commit, paths)
        )
        violations.extend(f"{commit[:12]}: {violation}" for violation in commit_violations)
    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--history",
        action="store_true",
        help="scan every commit reachable from HEAD instead of the tracked working tree",
    )
    arguments = parser.parse_args()
    violations = scan_history() if arguments.history else scan_working_tree()
    if violations:
        print("Public repository boundary violations:")
        for violation in violations:
            print(f"- {violation}")
        return 1
    print("Public repository boundary scan passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
