#!/usr/bin/env python3
"""Offline checker for same-site links in a generated Jenkins static site."""
from __future__ import annotations

import argparse
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urldefrag, urljoin, urlsplit


INTERNAL_HOSTS = {"jenkins.io", "www.jenkins.io", "localhost"}
SKIP_SCHEMES = {"", "http", "https"}


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.ids: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        for key in ("href", "src", "action", "poster", "data"):
            value = values.get(key)
            if value:
                self.links.append(value)
        srcset = values.get("srcset")
        if srcset:
            self.links.extend(
                part.strip().split()[0]
                for part in srcset.split(",")
                if part.strip()
            )
        if values.get("id"):
            self.ids.add(values["id"])
        if tag.lower() == "a" and values.get("name"):
            self.ids.add(values["name"])

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)


def parse_html(path: Path) -> LinkParser:
    parser = LinkParser()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    parser.close()
    return parser


def resolve_local_target(root: Path, source: Path, raw: str) -> tuple[Path | None, str]:
    absolute = urljoin("https://www.jenkins.io/" + source.relative_to(root).as_posix(), raw)
    parsed = urlsplit(absolute)
    if parsed.scheme not in SKIP_SCHEMES or (parsed.hostname and parsed.hostname.lower() not in INTERNAL_HOSTS):
        return None, "", False
    if parsed.hostname == "localhost" and parsed.port not in (None, 8888):
        return None, ""
    decoded = unquote(parsed.path)
    if not decoded or decoded == "/":
        decoded = "/index.html"
    candidate = (root / decoded.lstrip("/")).resolve()
    root_resolved = root.resolve()
    if root_resolved not in candidate.parents and candidate != root_resolved:
        return None, "", False
    candidates = [candidate]
    if decoded.endswith("/"):
        candidates.insert(0, candidate / "index.html")
    elif not candidate.suffix:
        candidates.extend([candidate / "index.html", candidate.with_suffix(".html")])
    target = next((p for p in candidates if p.is_file()), candidate)
    return target, parsed.fragment, True


def check_site(root: Path) -> list[str]:
    root = root.resolve()
    failures: list[str] = []
    html_files = sorted(root.rglob("*.html"))
    parsed_cache: dict[Path, LinkParser] = {}
    for source in html_files:
        parser = parse_html(source)
        parsed_cache[source] = parser
        for raw in parser.links:
            raw = raw.strip()
            if not raw or raw.startswith(("mailto:", "tel:", "javascript:", "data:")):
                continue
            target, fragment, is_internal = resolve_local_target(root, source, raw)
            if not is_internal:
                continue
            if not target.is_file():
                failures.append(f"{source.relative_to(root)}: missing target {raw!r}")
                continue
            if fragment and target.suffix.lower() in {".html", ".htm"}:
                target_parser = parsed_cache.get(target)
                if target_parser is None:
                    target_parser = parse_html(target)
                    parsed_cache[target] = target_parser
                if unquote(fragment) not in target_parser.ids:
                    failures.append(
                        f"{source.relative_to(root)}: missing fragment #{fragment} in {target.relative_to(root)}"
                    )
    return failures


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("site", nargs="?", type=Path, default=Path("build/checklinks"))
    args = cli.parse_args()
    if not args.site.is_dir():
        cli.error(f"site directory does not exist: {args.site}")
    failures = check_site(args.site)
    if failures:
        for failure in failures:
            print(f"ERROR: {failure}")
        print(f"Found {len(failures)} broken internal link(s).")
        return 1
    print(f"Validated internal links in {len(list(args.site.rglob('*.html')))} HTML file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
