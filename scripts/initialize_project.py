"""Initialize a downstream project from a clean BURC Launchpad checkout."""

from __future__ import annotations

import json
import keyword
import os
import re
import shlex
import subprocess
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

PACKAGES = ("robot_application", "robot_cpp", "robot_bringup", "robot_description")
PACKAGE_TOKEN = re.compile(r"\b(?:" + "|".join(PACKAGES) + r")\b")
MARKER = Path(".launchpad-project.json")
DEFAULT_ICON = "🚀"
PROJECT_ICON_HEADINGS = {
    Path("Makefile"): (
        (r"\n%b%s BURC Launchpad%b\n", '"$(BOLD)$(ORANGE)" '),
        (r"\n%s BURC Launchpad Application (simulation)\n", ""),
        (r"\n%s BURC Launchpad Application (hardware)\n", ""),
        (r"\n%s BURC Launchpad Tests\n", ""),
    ),
    Path("scripts/build.sh"): (
        (r"\n%b%s BURC Launchpad Build%b\n", '"${BOLD}${ORANGE}" '),
        (r"\n%bBuild complete. Ready for liftoff! %s%b\n", '"${BOLD}${ORANGE}" '),
    ),
    Path("scripts/cpp-lint.sh"): ((r"\n%s BURC Launchpad C/C++ Static Analysis\n", ""),),
    Path("scripts/cpp-test.sh"): ((r"\n%s BURC Launchpad C/C++ Tests\n", ""),),
    Path("scripts/smoke-test.sh"): ((r"\n%s BURC Launchpad Production Smoke Test\n", ""),),
}
ROOT_FILES = {
    Path("Makefile"),
    Path("README.md"),
    Path("pyproject.toml"),
    Path("pyrightconfig.json"),
    Path("scripts/smoke-test.sh"),
}
PACKAGE_TEXT = {
    ".cfg",
    ".cpp",
    ".hpp",
    ".md",
    ".py",
    ".sdf",
    ".srdf",
    ".txt",
    ".urdf",
    ".xacro",
    ".xml",
    ".yaml",
    ".yml",
}
METADATA_FILES = {
    Path(".devcontainer/devcontainer.json"),
    Path("Dockerfile"),
    Path("compose.yaml"),
    Path("uv.lock"),
}
REQUIRED_PACKAGE_METADATA: dict[Path, tuple[str, ...]] = {
    Path("src", package, "package.xml"): (f"<name>{package}</name>",) for package in PACKAGES
}
REQUIRED_PACKAGE_METADATA[Path("src/robot_bringup/package.xml")] += (
    "<exec_depend>robot_application</exec_depend>",
    "<exec_depend>robot_cpp</exec_depend>",
)
REQUIRED_PACKAGE_METADATA[Path("src/robot_application/setup.py")] = (
    'PACKAGE_NAME = "robot_application"',
)
REQUIRED_FILES = (
    ROOT_FILES
    | METADATA_FILES
    | REQUIRED_PACKAGE_METADATA.keys()
    | {
        Path("src/robot_application/resource/robot_application"),
        Path("src/robot_application/robot_application/__init__.py"),
        Path("src/robot_cpp/include/robot_cpp/application.hpp"),
    }
)


@dataclass(frozen=True)
class Change:
    source: Path
    destination: Path
    updated: bytes | None


@dataclass(frozen=True)
class MetadataRule:
    old: str
    new: str
    required: bool = True


def project_values(project: str, display: str) -> tuple[str, str]:
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*", project) or keyword.iskeyword(project):
        raise ValueError(
            "Use PROJECT with lowercase letters, digits, and single underscores "
            "between groups, starting with a letter. Python keywords are reserved."
        )
    if project == "robot":
        raise ValueError("PROJECT=robot is reserved for the Launchpad template.")
    display = display or project.replace("_", " ").title()
    if not display.strip() or not display.isprintable():
        raise ValueError("DISPLAY_NAME must contain visible text on a single line.")
    return project, display


def project_icon(icon: str) -> str:
    icon = icon or DEFAULT_ICON
    # Emoji sequences can contain zero-width joiners and Unicode tag characters.
    visible = [
        char for char in icon if char != "\u200d" and not "\U000e0020" <= char <= "\U000e007f"
    ]
    if not all(char.isprintable() for char in visible) or not any(
        unicodedata.category(char)[0] in "LNPS" for char in visible
    ):
        raise ValueError(
            "ICON must contain visible text on a single line without control characters."
        )
    return icon


def git(root: Path, *args: str) -> bytes:
    result = subprocess.run(
        ["git", *args],
        cwd=root,
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        capture_output=True,
        check=False,
    )
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace").strip())
    return result.stdout


def metadata_rules(project: str, display: str, icon: str) -> dict[Path, list[MetadataRule]]:
    quoted = json.dumps(display, ensure_ascii=False)
    description = json.dumps(f"ROS 2 workspace for {display}", ensure_ascii=False)
    distribution = project.replace("_", "-")
    xml_name = xml_escape(display)
    markdown = "".join(
        f"&#{ord(char)};" if char in r"""!"#$%&'()*+,-./:;<=>?@[\]^_`{|}~""" else char
        for char in display
    )
    rules = {
        Path(".devcontainer/devcontainer.json"): [
            MetadataRule('"name": "BURC Launchpad"', f'"name": {quoted}', required=False)
        ],
        Path("Dockerfile"): [
            MetadataRule(
                "WORKDIR /workspace\n",
                f'WORKDIR /workspace\n\nLABEL org.opencontainers.image.title="{project}"\n',
                required=False,
            ),
        ],
        Path("compose.yaml"): [MetadataRule("services:\n", f'name: "{project}"\n\nservices:\n')],
        Path("pyproject.toml"): [
            MetadataRule('name = "burc-launchpad-template"', f'name = "{distribution}"'),
            MetadataRule(
                'description = "Standardized ROS2 project template for BURC"',
                f"description = {description}",
                required=False,
            ),
        ],
        Path("uv.lock"): [
            MetadataRule('name = "burc-launchpad-template"', f'name = "{distribution}"')
        ],
        Path("README.md"): [
            MetadataRule(
                "![CI/CD](https://github.com/BURC-Operations-Support/launchpad-template/actions/workflows/ci.yaml/badge.svg)\n",
                "",
                required=False,
            ),
            MetadataRule("# BURC Launchpad\n", f"# {markdown}\n", required=False),
            MetadataRule("launchpad-runtime:local", f"{project}-runtime:local", required=False),
        ],
        Path("src/robot_description/README.md"): [
            MetadataRule("# Robot Description", f"# {markdown} Robot Description", required=False)
        ],
        Path("src/robot_application/setup.py"): [
            MetadataRule(
                '"BURC Launchpad example Python application"',
                json.dumps(f"{display} Python application", ensure_ascii=False),
                required=False,
            )
        ],
    }
    # Only replace the literal printf icon operand in project command files.
    # Make expands dollar signs before handing its recipes to the shell.
    for path, headings in PROJECT_ICON_HEADINGS.items():
        operand = shlex.quote(icon)
        if path == Path("Makefile"):
            operand = operand.replace("$", "$$")
        for heading, leading_arguments in headings:
            prefix = f"printf '{heading}' {leading_arguments}"
            rules.setdefault(path, []).append(
                MetadataRule(f"{prefix}'{DEFAULT_ICON}'", f"{prefix}{operand}", required=False)
            )

    for package, old, new in (
        (
            "robot_application",
            "BURC Launchpad example Python application",
            f"{xml_name} Python application",
        ),
        ("robot_cpp", "BURC Launchpad example C++ application", f"{xml_name} C++ application"),
        ("robot_bringup", "BURC Launchpad system bringup", f"{xml_name} system bringup"),
        (
            "robot_description",
            "Robot description and model assets for a BURC Launchpad project.",
            f"Robot description and model assets for {xml_name}.",
        ),
    ):
        rules[Path("src", package, "package.xml")] = [MetadataRule(old, new, required=False)]
    return rules


def plan_content(
    file: Path,
    source: Path,
    names: dict[str, str],
    rules: list[MetadataRule],
    in_package: bool,
) -> bytes | None:
    required_text = source in REQUIRED_FILES or any(rule.required for rule in rules)
    if in_package and not required_text and source.suffix.lower() not in PACKAGE_TEXT:
        return None

    original = file.read_bytes()
    try:
        content = original.decode("utf-8")
    except UnicodeDecodeError:
        content = None
    if content is None or "\0" in content:
        if required_text:
            raise ValueError(f"Expected UTF-8 template text: {source}")
        return None

    for expected in REQUIRED_PACKAGE_METADATA.get(source, ()):
        if expected not in content:
            raise ValueError(f"Expected template metadata is missing in {source}: {expected!r}")

    # Package tokens are replaced once, before inserting user-provided metadata.
    updated = PACKAGE_TOKEN.sub(lambda match: names[match[0]], content)
    for rule in rules:
        if rule.required and rule.old not in updated:
            raise ValueError(f"Expected template metadata is missing in {source}: {rule.old!r}")
        updated = updated.replace(rule.old, rule.new)
    return updated.encode("utf-8") if updated != content else None


def plan(root: Path, project: str, display: str, icon: str) -> list[Change]:
    if git(root, "rev-parse", "--show-prefix").strip():
        raise ValueError("Run Liftoff from the root of the template checkout.")
    marker = root / MARKER
    if os.path.lexists(marker):
        if not marker.is_symlink() and marker.is_file() and marker.stat().st_size == 0:
            raise ValueError(f"Initialization is in progress or interrupted ({MARKER}).")
        raise ValueError(f"This checkout is already initialized ({MARKER}).")
    if git(root, "status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none"):
        raise ValueError("Liftoff requires a clean Git working tree, including untracked files.")

    index_entries = git(root, "ls-files", "-v", "-z").split(b"\0")
    if any(entry and (entry[:1].islower() or entry.startswith(b"S ")) for entry in index_entries):
        raise ValueError("Git has assume-unchanged or skip-worktree entries. Use a full checkout.")
    tracked = {Path(os.fsdecode(entry[2:])) for entry in index_entries if entry}
    rules = metadata_rules(project, display, icon)
    if missing := REQUIRED_FILES - tracked:
        raise ValueError(f"Expected tracked template file is missing: {min(missing)}")

    names = {package: project + package.removeprefix("robot") for package in PACKAGES}
    if (root / "src").is_symlink() or not (root / "src").is_dir():
        raise ValueError("Expected a regular src directory.")
    for parent, new_names in ((root, [MARKER.name]), (root / "src", names.values())):
        existing = {item.name.casefold() for item in parent.iterdir()}
        for name in new_names:
            if name.casefold() in existing:
                raise ValueError(f"Destination already exists: {(parent / name).relative_to(root)}")
            if len(os.fsencode(name)) > os.pathconf(parent, "PC_NAME_MAX"):
                raise ValueError(f"Destination name is too long: {name}")

    changes = []
    destinations: dict[str, Path] = {}
    name_limit = os.pathconf(root / "src", "PC_NAME_MAX")
    path_limit = os.pathconf(root / "src", "PC_PATH_MAX")
    package_roots = {("src", package) for package in PACKAGES}
    for source in sorted(tracked):
        in_package = len(source.parts) > 2 and source.parts[:2] in package_roots
        if not (
            in_package
            or source in ROOT_FILES
            or source in rules
            or source == Path("tests/integration/test_motor_emulation.py")
        ):
            continue
        file = root / source
        if not file.is_file() or any(
            (root / part).is_symlink() for part in (source, *source.parents)
        ):
            raise ValueError(f"Expected a regular template file: {source}")
        destination = (
            Path(*(names.get(part, part) for part in source.parts)) if in_package else source
        )
        if len(os.fsencode(root / destination)) >= path_limit:
            raise ValueError(f"Destination path is too long: {destination}")
        for new_path in (destination, *destination.parents):
            old_path = Path(*source.parts[: len(new_path.parts)])
            if len(os.fsencode(new_path.name)) > name_limit:
                raise ValueError(f"Destination name is too long: {new_path}")
            key = str(new_path).casefold()
            if destinations.setdefault(key, old_path) != old_path:
                raise ValueError(f"Multiple paths map to destination: {new_path}")
        updated = plan_content(file, source, names, rules.get(source, []), in_package)
        if destination != source or updated is not None:
            changes.append(Change(source, destination, updated))
    return changes


def apply_changes(root: Path, changes: list[Change]) -> None:
    old_dirs = set()
    for change in changes:
        source, destination = root / change.source, root / change.destination
        if change.source != change.destination:
            destination.parent.mkdir(parents=True, exist_ok=True)
            source.rename(destination)
            old_dirs.update(
                directory
                for directory in source.parents
                if directory != root / "src" and root / "src" in directory.parents
            )
        if change.updated is not None:
            destination.write_bytes(change.updated)

    for directory in sorted(old_dirs, key=lambda path: (-len(path.parts), path)):
        if not any(directory.iterdir()):
            directory.rmdir()


def apply(root: Path, changes: list[Change], project: str, display: str, icon: str) -> None:
    # Reserve the checkout before the first edit so two Liftoff runs cannot apply concurrently.
    with (root / MARKER).open("x", encoding="utf-8") as marker:
        apply_changes(root, changes)
        json.dump(
            {"project": project, "display_name": display, "icon": icon},
            marker,
            ensure_ascii=False,
            indent=2,
        )
        marker.write("\n")


def main() -> int:
    print("\n🚀 BURC Launchpad Liftoff", flush=True)
    try:
        project, display = project_values(os.getenv("PROJECT", ""), os.getenv("DISPLAY_NAME", ""))
        icon = project_icon(os.getenv("ICON", ""))
        dry_run = os.getenv("DRY_RUN", "")
        if dry_run not in ("", "0", "1"):
            raise ValueError("Set DRY_RUN=1 to preview changes or DRY_RUN=0 to apply them.")
        root = Path.cwd()
        changes = plan(root, project, display, icon)
        print(f"[INFO] Project: {project} ({display}) {icon}")
        for change in changes:
            if change.source != change.destination:
                print(f"[INFO] Rename {change.source} -> {change.destination}")
            if change.updated is not None:
                print(f"[INFO] Update {change.destination}")
        print(f"[INFO] Add {MARKER}")
        if dry_run == "1":
            print("[SUCCESS] Dry run complete.")
        else:
            apply(root, changes, project, display, icon)
            print("[SUCCESS] Project initialized. Review the changes with git status.")
    except (OSError, ValueError) as error:
        print(f"[FAIL] {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
