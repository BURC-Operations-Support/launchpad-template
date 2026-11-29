"""Host-side Liftoff tests. Run with python3 -m unittest discover -s tests."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

REPO = Path(__file__).resolve().parents[1]


class TestProjectInitialization(unittest.TestCase):
    def setUp(self) -> None:
        if not (REPO / "src/robot_application/package.xml").exists():
            self.skipTest("Liftoff integration tests require an uninitialized template checkout.")
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        files = (
            subprocess.check_output(
                ["git", "-c", f"safe.directory={REPO}", "ls-files", "-z"], cwd=REPO
            )
            .decode()
            .split("\0")
        )
        files.extend(("scripts/initialize_project.py", "tests/test_project_initialization.py"))
        for name in sorted(set(filter(None, files))):
            source = REPO / name
            if source.is_file() and name != ".launchpad-project.json":
                destination = self.root / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
        self.git("init", "-q")
        self.commit()

    def git(self, *args: str) -> str:
        return subprocess.check_output(
            ["git", "-c", "user.name=Liftoff Test", "-c", "user.email=liftoff@example.com", *args],
            cwd=self.root,
            text=True,
        )

    def commit(self) -> None:
        self.git("add", "--all")
        self.git("commit", "-qm", "Template snapshot")

    def run_liftoff(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["make", "liftoff", *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )

    def read(self, filename: str) -> str:
        return (self.root / filename).read_text(encoding="utf-8")

    def check_success(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_invalid_identifiers(self) -> None:
        for project in ("", "Arctos", "9arctos", "a-b", "a__b", "a_", "for", "robot", "../escape"):
            with self.subTest(project=project):
                result = self.run_liftoff(f"PROJECT={project}")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("[FAIL]", result.stderr)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_dry_run_uses_default_display_name_and_preserves_checkout(self) -> None:
        index = (self.root / ".git/index").read_bytes()
        result = self.run_liftoff("PROJECT=arctos_2", "DRY_RUN=1")
        self.check_success(result)
        self.assertIn("arctos_2 (Arctos 2)", result.stdout)
        self.assertIn("src/arctos_2_application/", result.stdout)
        self.assertFalse((self.root / ".launchpad-project.json").exists())
        self.assertEqual((self.root / ".git/index").read_bytes(), index)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_initialization_updates_project_and_preserves_platform(self) -> None:
        platform_files = (
            "scripts/liftoff.sh",
            "scripts/launchpad-env.sh",
            "scripts/preflight.sh",
            "scripts/update-platform.sh",
            ".github/workflows/ci.yaml",
            "scripts/initialize_project.py",
            "tests/test_project_initialization.py",
        )
        originals = {name: self.read(name) for name in platform_files}
        ignored = self.root / "src/robot_cpp/__pycache__/cache.pyc"
        ignored.parent.mkdir()
        ignored.write_bytes(b"\x00robot_cpp")
        result = self.run_liftoff("PROJECT=arctos_rover", 'DISPLAY_NAME=ARCTOS & "Rovers"')
        self.check_success(result)

        display = 'ARCTOS & "Rovers"'
        self.assertEqual(
            json.loads(self.read(".launchpad-project.json")),
            {"project": "arctos_rover", "display_name": display},
        )
        self.assertEqual(json.loads(self.read(".devcontainer/devcontainer.json"))["name"], display)
        self.assertEqual(self.read("compose.yaml").splitlines()[0], 'name: "arctos_rover"')
        self.assertIn('org.opencontainers.image.title="arctos_rover"', self.read("Dockerfile"))
        for suffix in ("application", "bringup", "cpp", "description"):
            name = f"arctos_rover_{suffix}"
            manifest = ElementTree.fromstring(self.read(f"src/{name}/package.xml"))
            self.assertEqual(manifest.findtext("name"), name)
            self.assertIn(display, manifest.findtext("description") or "")
            self.assertFalse((self.root / f"src/robot_{suffix}/package.xml").exists())
        app = self.root / "src/arctos_rover_application"
        self.assertTrue((app / "resource/arctos_rover_application").is_file())
        self.assertTrue((app / "arctos_rover_application/__main__.py").is_file())
        self.assertIn(
            "namespace arctos_rover_cpp",
            self.read("src/arctos_rover_cpp/include/arctos_rover_cpp/application.hpp"),
        )
        self.assertIn("APP_PACKAGE := arctos_rover_bringup", self.read("Makefile"))
        help_output = subprocess.check_output(["make", "help"], cwd=self.root, text=True)
        self.assertEqual(subprocess.check_output(["make"], cwd=self.root, text=True), help_output)
        self.assertIn("🚀 BURC Launchpad", help_output)
        self.assertIn("arctos_rover_bringup/bringup_launch.py", help_output)
        self.assertIn("import arctos_rover_application", self.read("scripts/smoke-test.sh"))
        for name in ("pyproject.toml", "uv.lock"):
            self.assertIn('name = "arctos-rover"', self.read(name))
        self.assertIn("src/arctos_rover_application", self.read("pyrightconfig.json"))
        self.assertIn("launchpad:main", self.read("Dockerfile"))
        self.assertIn("LAUNCHPAD_ENV", self.read("Dockerfile"))
        self.assertIn("LAUNCHPAD_MODE", self.read("README.md"))
        self.assertIn("LAUNCHPAD_ANALYSIS_JOBS", self.read("Makefile"))
        self.assertIn("launchpad-pytest", self.read("Makefile"))
        self.assertIn("authored by Cole H. Shaigec", self.read("README.md"))
        self.assertEqual(ignored.read_bytes(), b"\x00robot_cpp")
        for name, original in originals.items():
            self.assertEqual(self.read(name), original)

        self.commit()
        repeated = self.run_liftoff("PROJECT=another")
        self.assertNotEqual(repeated.returncode, 0)
        self.assertIn("already initialized", repeated.stderr)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_relocates_package_assets_with_selective_content_updates(self) -> None:
        mesh = b"robot_description" + bytes(80 - len("robot_description")) + bytes(4)
        assets = (
            ("robot_description/meshes/body.stl", mesh, mesh),
            (
                "robot_description/urdf/body.urdf",
                b'<robot name="robot_description"/>\r\n',
                b'<robot name="arctos_description"/>\r\n',
            ),
            (
                "robot_bringup/config/controllers.yaml",
                b"package: robot_application\n",
                b"package: arctos_application\n",
            ),
            (
                "robot_description/models/calibration.data",
                b"robot_description",
                b"robot_description",
            ),
            ("robot_bringup/config/legacy.yml", b"robot_bringup: \xff\n", b"robot_bringup: \xff\n"),
            ("robot_bringup/config/binary.yml", b"robot_bringup\0", b"robot_bringup\0"),
        )
        for name, original, _ in assets:
            path = self.root / "src" / name
            path.write_bytes(original)
        self.commit()

        self.check_success(self.run_liftoff("PROJECT=arctos"))

        for name, _, expected in assets:
            with self.subTest(asset=name):
                source = self.root / "src" / name
                destination = self.root / "src" / name.replace("robot_", "arctos_", 1)
                self.assertFalse(source.exists())
                self.assertEqual(destination.read_bytes(), expected)
        self.assertFalse((self.root / "src/robot_description").exists())
        self.assertFalse((self.root / "src/robot_bringup").exists())

    def test_missing_cosmetic_metadata_is_allowed(self) -> None:
        readme = self.root / "README.md"
        text = self.read("README.md")
        self.assertTrue(text.startswith("![CI/CD]"))
        readme.write_text(text.split("\n", 1)[1], encoding="utf-8")
        self.commit()

        self.check_success(self.run_liftoff("PROJECT=arctos"))
        self.assertIn("# Arctos\n", self.read("README.md"))

    def test_missing_required_metadata_is_rejected_before_mutation(self) -> None:
        for filename, original, replacement in (
            ("uv.lock", 'name = "burc-launchpad-template"', 'name = "other-workspace"'),
            (
                "src/robot_bringup/package.xml",
                "<exec_depend>robot_cpp</exec_depend>",
                "<exec_depend>other_cpp</exec_depend>",
            ),
        ):
            with self.subTest(file=filename):
                path = self.root / filename
                text = self.read(filename)
                self.assertIn(original, text)
                path.write_text(text.replace(original, replacement), encoding="utf-8")
                self.commit()

                result = self.run_liftoff("PROJECT=arctos")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f"Expected template metadata is missing in {filename}", result.stderr)
                self.assertEqual(self.git("status", "--porcelain"), "")
                self.assertFalse((self.root / "src/arctos_bringup").exists())
                self.assertFalse((self.root / ".launchpad-project.json").exists())

                path.write_text(text, encoding="utf-8")
                self.commit()

    def test_collision_is_detected_before_mutation(self) -> None:
        (self.root / "src/ARCTOS_CPP").mkdir()
        result = self.run_liftoff("PROJECT=arctos")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Destination already exists", result.stderr)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_dirty_checkout_is_rejected(self) -> None:
        readme = self.root / "README.md"
        readme.write_text(self.read("README.md") + "\nLocal edit\n", encoding="utf-8")
        result = self.run_liftoff("PROJECT=arctos")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("clean Git working tree", result.stderr)
        self.assertTrue(self.read("README.md").endswith("Local edit\n"))
        self.assertFalse((self.root / "src/arctos_cpp").exists())

    def test_make_expansion_is_literal(self) -> None:
        result = self.run_liftoff(
            "PROJECT=arctos", "DISPLAY_NAME=$(shell touch unexpected)", "DRY_RUN=1"
        )
        self.check_success(result)
        self.assertIn("$(shell touch unexpected)", result.stdout)
        self.assertFalse((self.root / "unexpected").exists())


if __name__ == "__main__":
    unittest.main()
