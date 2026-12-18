#!/usr/bin/env python3
"""Static smoke checks for the STANALYTIX portfolio; no third-party packages."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_FILES = ("index.html", "styles.css", "script.js")
REQUIRED_IDS = {
    "home", "expertise", "achievements", "projects", "experience", "about",
    "contact", "lang", "theme", "skillsGrid", "achievementGrid", "projectGrid",
    "otherGrid", "experienceGrid",
}


class SiteParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = Counter()
        self.refs = []
        self.tags = set()

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        self.tags.add(tag)
        if attributes.get("id"):
            self.ids[attributes["id"]] += 1
        for key in ("href", "src"):
            if key in attributes and attributes[key]:
                self.refs.append((tag, key, attributes[key]))


def main():
    errors = []
    for name in REQUIRED_FILES:
        path = ROOT / name
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f"Missing or empty required file: {name}")
    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1

    parser = SiteParser()
    parser.feed((ROOT / "index.html").read_text(encoding="utf-8"))
    parser.close()
    for tag in ("html", "head", "title", "body", "main"):
        if tag not in parser.tags:
            errors.append(f"Missing expected HTML element: {tag}")
    for identifier in sorted(REQUIRED_IDS - parser.ids.keys()):
        errors.append(f"Missing required id: {identifier}")
    for identifier, count in sorted(parser.ids.items()):
        if count > 1:
            errors.append(f"Duplicate id: {identifier} ({count})")

    referenced_assets = set()
    for tag, attr, value in parser.refs:
        url = urlsplit(value)
        # Intentionally skip external/network URLs; this test is offline.
        if url.scheme or url.netloc:
            continue
        path = unquote(url.path).lstrip("/")
        if path:
            target = (ROOT / path).resolve()
            if not target.is_relative_to(ROOT):
                errors.append(f"Reference outside website root: {value}")
                continue
            if target.is_dir():
                target = target / "index.html"
            if not target.is_file():
                errors.append(f"Broken local reference: <{tag} {attr}={value!r}>")
            else:
                referenced_assets.add(target.relative_to(ROOT).as_posix())
        if url.fragment and path in ("", "index.html"):
            fragment = unquote(url.fragment)
            if fragment not in parser.ids:
                errors.append(f"Broken in-page anchor: {value}")

    for asset in ("styles.css", "script.js"):
        if asset not in referenced_assets:
            errors.append(f"Required asset is not linked from index.html: {asset}")

    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1
    print(f"PASS: {len(REQUIRED_FILES)} required files, {len(REQUIRED_IDS)} required IDs, "
          f"{len(parser.refs)} HTML references; no duplicate IDs or broken local references.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
