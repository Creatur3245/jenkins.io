from pathlib import Path

from scripts.check_internal_links import check_site


def test_detects_missing_local_file_and_fragment(tmp_path: Path):
    (tmp_path / "index.html").write_text(
        '<a href="/missing.html">missing</a>'
        '<a href="/target.html#absent">fragment</a>',
        encoding="utf-8",
    )
    (tmp_path / "target.html").write_text('<h1 id="present">ok</h1>', encoding="utf-8")
    failures = check_site(tmp_path)
    assert any("missing.html" in failure for failure in failures)
    assert any("#absent" in failure for failure in failures)


def test_resolves_directory_and_ignores_external_links(tmp_path: Path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "index.html").write_text('<a href="https://example.org/out">external</a>', encoding="utf-8")
    (tmp_path / "index.html").write_text('<a href="/docs/">docs</a>', encoding="utf-8")
    assert check_site(tmp_path) == []
