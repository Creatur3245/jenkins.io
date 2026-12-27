import tempfile
import unittest
from pathlib import Path

from scripts.check_internal_links import check_site


class InternalLinkCheckerTests(unittest.TestCase):
    def test_detects_missing_local_file_and_fragment(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.html").write_text(
                '<a href="/missing.html">missing</a>'
                '<a href="/target.html#absent">fragment</a>',
                encoding="utf-8",
            )
            (root / "target.html").write_text(
                '<h1 id="present">ok</h1>', encoding="utf-8"
            )
            failures = check_site(root)
            self.assertTrue(any("missing.html" in item for item in failures))
            self.assertTrue(any("#absent" in item for item in failures))

    def test_resolves_directory_and_ignores_external_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            docs = root / "docs"
            docs.mkdir()
            (docs / "index.html").write_text(
                '<a href="https://example.org/out">external</a>', encoding="utf-8"
            )
            (root / "index.html").write_text(
                '<a href="/docs/">docs</a>', encoding="utf-8"
            )
            self.assertEqual(check_site(root), [])


if __name__ == "__main__":
    unittest.main()
