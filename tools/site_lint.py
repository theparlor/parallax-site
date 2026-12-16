#!/usr/bin/env python3
"""Lint for this static site repo. Standard library only, no network, no model call.

Run from anywhere:  python3 tools/site_lint.py [repo-root]
Exit 0 when the site is clean, 1 when a check found something, 2 on a usage error.
It runs before every land (see pre_land in .agents/repository-policy.json).

Each check names the failure it guards:

  noindex   The page is pre-launch and must stay out of search engines. Guards
            against an edit that drops, moves or weakens the robots meta tag in
            index.html, after which the page would be indexed.
  robots    robots.txt must refuse every crawler. Guards against an edit that
            empties the Disallow rule, adds an Allow rule, or removes the file.
  glyphs    No em dash, en dash, arrow or ellipsis character in the page or the
            prose files, written literally or as an HTML character reference.
            Guards against one coming back in a wording edit on a public page.
  homepath  No machine home path in a public file. Guards against a local
            folder name leaking onto the public site or its repo page.
  codes     No internal decision number in a public file. Guards against a
            record id that means nothing to an outside reader, and shows the
            shape of private records, coming back into the README or the page.
"""
from __future__ import annotations

import html
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

# Em dash, en dash, ellipsis, and the whole arrows block (left arrow to the end
# of the block). Written as escapes so this file passes its own check.
BANNED = {0x2014: "em dash", 0x2013: "en dash", 0x2026: "ellipsis"}
ARROWS = range(0x2190, 0x2200)

# Root files the public sees, plus the check's own code. Folders that the
# session kit manages (.agents, .intent) are not this lint's to judge.
PROSE_SUFFIXES = {".html", ".md", ".txt"}
CODE_DIRS = ("tools", "tests")

CHAR_REF = re.compile(r"&#?[A-Za-z0-9]+;")
HOME_PATH = re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+/")
# A decision number: two to four capital letters, "DDR", then digits. The
# pattern does not match its own source text, so this file passes its check.
DECISION_CODE = re.compile(r"\b[A-Z]{2,4}-DDR-\d+")


def banned_name(ch: str) -> str | None:
    cp = ord(ch)
    if cp in BANNED:
        return BANNED[cp]
    if cp in ARROWS:
        return "arrow"
    return None


class _RobotsMeta(HTMLParser):
    """Collects every <meta name="robots"> and whether it sits inside <head>."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_head = False
        self.found: list[tuple[bool, str]] = []  # (inside head, content)

    def handle_starttag(self, tag, attrs):
        if tag == "head":
            self.in_head = True
        elif tag == "meta":
            a = {k.lower(): (v or "") for k, v in attrs}
            if a.get("name", "").strip().lower() == "robots":
                self.found.append((self.in_head, a.get("content", "")))

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False


def check_noindex(page: str) -> list[str]:
    """Findings for the robots meta tag of one HTML page."""
    p = _RobotsMeta()
    p.feed(page)
    p.close()
    in_head = [c for inside, c in p.found if inside]
    out = []
    if not in_head:
        where = "only outside <head>" if p.found else "missing"
        out.append(f'noindex: <meta name="robots"> is {where}; crawlers would index the page')
    for inside, content in p.found:
        tokens = {t.strip().lower() for t in content.split(",")}
        if "noindex" not in tokens and "none" not in tokens:
            out.append(f'noindex: <meta name="robots" content="{content}"> does not say noindex')
    return out


def check_robots(text: str | None) -> list[str]:
    """Findings for robots.txt: the group for every crawler must disallow the whole site."""
    if text is None:
        return ["robots: robots.txt is missing; nothing tells crawlers to stay out"]
    out = []
    agents: list[str] = []
    star_rules: list[tuple[str, str]] = []
    last_was_agent = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, value = (s.strip() for s in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if not last_was_agent:
                agents = []
            agents.append(value)
            last_was_agent = True
            continue
        last_was_agent = False
        if key == "allow" and value:
            out.append(f"robots: 'Allow: {value}' opens part of the site to crawlers")
        if "*" in agents and key in ("allow", "disallow"):
            star_rules.append((key, value))
    if ("disallow", "/") not in star_rules:
        out.append("robots: the 'User-agent: *' group has no 'Disallow: /' rule")
    return out


def check_glyphs(name: str, text: str) -> list[str]:
    """Findings for banned characters, literal or written as a character reference."""
    out = []
    is_html = name.lower().endswith(".html")
    for n, line in enumerate(text.splitlines(), 1):
        for ch in line:
            what = banned_name(ch)
            if what:
                out.append(f"glyphs: {name}:{n}: {what} (U+{ord(ch):04X})")
        if is_html:
            for ref in CHAR_REF.findall(line):
                for ch in html.unescape(ref):
                    what = banned_name(ch)
                    if what:
                        out.append(f"glyphs: {name}:{n}: {what} written as {ref}")
    return out


def check_home_paths(name: str, text: str) -> list[str]:
    """Findings for a machine home path in a file the public can read."""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if HOME_PATH.search(line):
            out.append(f"homepath: {name}:{n}: a machine home path is written in a public file")
    return out


def check_codes(name: str, text: str) -> list[str]:
    """Findings for an internal decision number in a file the public can read."""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        for m in DECISION_CODE.finditer(line):
            out.append(f"codes: {name}:{n}: internal decision number {m.group(0)} in a public file")
    return out


def files_to_scan(root: Path) -> list[Path]:
    found = [p for p in sorted(root.iterdir()) if p.is_file() and p.suffix.lower() in PROSE_SUFFIXES]
    for d in CODE_DIRS:
        folder = root / d
        if folder.is_dir():
            found += [p for p in sorted(folder.rglob("*")) if p.is_file() and p.suffix in PROSE_SUFFIXES | {".py"}]
    return found


def lint(root: Path) -> list[str]:
    """Every finding for the repo at root. An empty list means the site is clean."""
    out = []
    page = root / "index.html"
    if page.is_file():
        out += check_noindex(page.read_text(encoding="utf-8"))
    else:
        out.append("noindex: index.html is missing; the site has no page")
    robots = root / "robots.txt"
    out += check_robots(robots.read_text(encoding="utf-8") if robots.is_file() else None)
    for p in files_to_scan(root):
        name = p.relative_to(root).as_posix()
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            out.append(f"glyphs: {name}: not valid UTF-8, so it could not be checked")
            continue
        out += check_glyphs(name, text)
        out += check_home_paths(name, text)
        out += check_codes(name, text)
    return out


def main(argv: list[str]) -> int:
    if len(argv) > 2:
        print("usage: site_lint.py [repo-root]", file=sys.stderr)
        return 2
    root = Path(argv[1]) if len(argv) == 2 else Path(__file__).resolve().parent.parent
    if not root.is_dir():
        print(f"site_lint: not a folder: {root}", file=sys.stderr)
        return 2
    findings = lint(root)
    for f in findings:
        print(f)
    if findings:
        print(f"site lint: {len(findings)} finding(s)")
        return 1
    print(f"site lint ok: noindex, robots, glyphs, home paths and decision numbers checked in {len(files_to_scan(root))} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
