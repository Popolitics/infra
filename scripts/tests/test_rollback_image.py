import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "rollback_image.py"
IMAGE = "ghcr.io/popolitics/frontend"


class RollbackImageTests(unittest.TestCase):
    def run_update(self, content: str, tag: str, image: str = IMAGE):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "kustomization.yaml"
            with path.open("w", encoding="utf-8", newline="") as file:
                file.write(content)
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(path), image, tag],
                capture_output=True,
                text=True,
            )
            with path.open(encoding="utf-8", newline="") as file:
                updated = file.read()
        return result, updated

    def test_updates_only_matching_tag_and_preserves_format(self):
        content = (
            "images:\r\n"
            "  - name: ghcr.io/popolitics/frontend\r\n"
            "    newTag: \"old\" # selected\r\n"
            "  - name: ghcr.io/popolitics/other\r\n"
            "    newTag: other\r\n"
        )
        result, updated = self.run_update(content, "abc123")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(updated, content.replace('"old"', '"abc123"'))

    def test_same_tag_does_not_change_file(self):
        content = "images:\n  - name: ghcr.io/popolitics/frontend\n    newTag: 'abc123'\n"
        result, updated = self.run_update(content, "abc123")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(updated, content)

    def test_rejects_missing_or_duplicate_image(self):
        entry = "  - name: ghcr.io/popolitics/frontend\n    newTag: old\n"
        for content in ("images: []\n", "images:\n" + entry + entry):
            with self.subTest(content=content):
                result, updated = self.run_update(content, "abc123")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(updated, content)

    def test_rejects_invalid_tag_without_modifying_file(self):
        content = "images:\n  - name: ghcr.io/popolitics/frontend\n    newTag: old\n"
        for tag in ("bad tag", "-bad", "x" * 129):
            with self.subTest(tag=tag):
                result, updated = self.run_update(content, tag)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(updated, content)


if __name__ == "__main__":
    unittest.main()
