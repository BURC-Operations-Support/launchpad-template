"""
BURC Launchpad — Compilation Database Analysis

Executes Clang-tidy against project-owned translation units
registered in a CMake compilation database.
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import TypedDict


class CompilationEntry(TypedDict):
    directory: str
    file: str


def analyze(database: Path) -> None:
    """Analyze project source files in a compilation database."""

    source_root: Path = Path("src").resolve()
    build_dir: Path = database.resolve().parent

    with database.open(encoding="utf-8") as stream:
        entries: list[CompilationEntry] = json.load(stream)

    files: set[Path] = set()

    for entry in entries:
        source: Path = (Path(entry["directory"]) / entry["file"]).resolve()

        if source.is_relative_to(source_root):
            files.add(source)

    for source in sorted(files):
        print(
            f"[INFO] Analyzing {source.relative_to(source_root)}",
            flush=True,
        )

        subprocess.run(
            [
                "clang-tidy",
                "-p",
                str(build_dir),
                str(source),
            ],
            check=True,
        )


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: cpp-lint.py <compile_commands.json>")

    analyze(Path(sys.argv[1]))


if __name__ == "__main__":
    main()
