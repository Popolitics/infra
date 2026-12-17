import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "previous_image.py"
IMAGE = "ghcr.io/popolitics/frontend"
OVERLAY = Path("overlay") / "kustomization.yaml"


class PreviousImageTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.repo = Path(self.directory.name)
        self.git("init", "--quiet")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        hooks = self.repo / "empty-hooks"
        hooks.mkdir()
        self.git("config", "core.hooksPath", str(hooks))
        (self.repo / OVERLAY).parent.mkdir()

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.repo, check=True, capture_output=True, text=True
        )

    def commit(self, content: str):
        (self.repo / OVERLAY).write_text(content, encoding="utf-8")
        self.git("add", str(OVERLAY))
        self.git(
            "commit",
            "--quiet",
            "-m",
            "test: update fixture",
            "-m",
            "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>",
        )

    def content(self, tag: str) -> str:
        return f'images:\n  - name: {IMAGE}\n    newTag: "{tag}"\n'

    def find_previous(self):
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(OVERLAY), IMAGE],
            cwd=self.repo,
            capture_output=True,
            text=True,
            env=env,
        )

    def test_selects_last_distinct_tag_and_skips_unrelated_edits(self):
        self.commit(self.content("old"))
        self.commit(self.content("current"))
        self.commit(self.content("current") + "# unrelated change\n")
        result = self.find_previous()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "old")

    def test_skips_versions_without_an_explicit_image(self):
        self.commit(self.content("old"))
        self.commit("resources: []\n")
        self.commit(self.content("current"))
        result = self.find_previous()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "old")
        self.assertIn("Aucun tag explicite", result.stderr)

    def test_reports_when_no_previous_tag_exists(self):
        self.commit(self.content("current"))
        result = self.find_previous()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Aucun tag precedent", result.stderr)


if __name__ == "__main__":
    unittest.main()
