"""Regression checks for the host-side Make command reference."""

import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


class TestMakeHelp(unittest.TestCase):
    def test_default_help_documents_public_targets_without_project_tools(self) -> None:
        make = shutil.which("make")
        if make is None:
            self.skipTest("Make is required to test the command reference.")
        makefile = (REPO / "Makefile").read_text(encoding="utf-8")
        self.assertRegex(makefile, r"(?m)^\.DEFAULT_GOAL\s*:=\s*help\s*$")
        phony = re.search(r"(?m)^\.PHONY: (.+)$", makefile.replace("\\\n", " "))
        self.assertIsNotNone(phony)
        assert phony is not None
        targets = set(phony[1].split())
        self.assertIn("help", targets)

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            (bin_dir / "printf").symlink_to("/usr/bin/printf")
            shutil.copyfile(REPO / "Makefile", root / "Makefile")
            (root / "help").touch()
            environment = {"PATH": str(bin_dir), "LC_ALL": "C"}
            output = subprocess.check_output([make], cwd=root, env=environment)
            explicit = subprocess.check_output([make, "help"], cwd=root, env=environment)
            self.assertEqual(output, explicit)
            self.assertEqual({path.name for path in root.iterdir()}, {"Makefile", "help", "bin"})
            self.assertEqual((root / "Makefile").read_text(encoding="utf-8"), makefile)
            self.assertEqual((root / "help").read_bytes(), b"")

        reference = output.decode("utf-8")
        self.assertIn("\x1b[38;5;208m🚀 BURC Launchpad", reference)
        self.assertEqual(set(re.findall(r"(?m)^  make ([\w-]+) +", reference)), targets)
