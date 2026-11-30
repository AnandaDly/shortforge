from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


BUNDLE = Path(__file__).resolve().parents[1] / "skills" / "shortforge"


class SkillValidationTests(unittest.TestCase):
    def run_validator(self, path, *arguments):
        return subprocess.run(
            [sys.executable, str(path / "scripts" / "validate.py"), *arguments],
            cwd=path.parent, capture_output=True, text=True, encoding="utf-8",
        )

    def test_bundle_validates_from_copied_install(self):
        with tempfile.TemporaryDirectory() as directory:
            copied = Path(directory) / "install space" / "shortforge"
            shutil.copytree(BUNDLE, copied)
            result = self.run_validator(copied, "skill")
            self.assertEqual(result.returncode, 0, result.stderr)
            result = self.run_validator(copied, "profile", str(copied / "assets" / "profile-template.json"))
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_reference_and_parent_escape_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            copied = Path(directory) / "shortforge"
            shutil.copytree(BUNDLE, copied)
            skill = copied / "SKILL.md"
            body = skill.read_text(encoding="utf-8")
            (copied.parent / "external.md").touch()
            for destination, target in (
                ("references/missing.md", "references/missing.md"),
                ("../external.md", "../external.md"),
                ('references/missing.md "Reference title"', "references/missing.md"),
                ("<references/missing file.md>", "references/missing file.md"),
            ):
                with self.subTest(target=target):
                    skill.write_text(body + f"\n[Bad reference]({destination})\n", encoding="utf-8")
                    result = self.run_validator(copied, "skill")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(target, result.stderr)
