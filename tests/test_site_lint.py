"""Tests for tools/site_lint.py. Standard library only.

Run:  python3 -m unittest discover -s tests -q

Why these exist: a lint that cannot fail is worse than none. Each test below
breaks the site in one way and proves the lint refuses it, so the land gate
that runs the lint is known to catch the failure it is there for.
"""
import importlib.util
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("site_lint", REPO / "tools" / "site_lint.py")
site_lint = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(site_lint)

GOOD_PAGE = '<!DOCTYPE html><html><head><meta name="robots" content="noindex, nofollow"><title>t</title></head><body><p>a &middot; b &times; c &#9874;</p></body></html>\n'
GOOD_ROBOTS = "User-agent: *\nDisallow: /\n"
EM, EN, ELLIPSIS, ARROW = chr(0x2014), chr(0x2013), chr(0x2026), chr(0x2192)


def make_site(folder: Path, page: str = GOOD_PAGE, robots: str | None = GOOD_ROBOTS, readme: str = "# site\n") -> Path:
    (folder / "index.html").write_text(page, encoding="utf-8")
    if robots is not None:
        (folder / "robots.txt").write_text(robots, encoding="utf-8")
    (folder / "README.md").write_text(readme, encoding="utf-8")
    return folder


class RealRepo(unittest.TestCase):
    # Guards: the repo as committed breaks one of its own rules and nobody notices.
    def test_the_committed_site_is_clean(self):
        self.assertEqual(site_lint.lint(REPO), [])

    # Guards: the lint passes because it scanned nothing (a renamed page, an empty glob).
    def test_the_scan_reaches_the_page_the_readme_and_the_lint_itself(self):
        names = {p.relative_to(REPO).as_posix() for p in site_lint.files_to_scan(REPO)}
        for must in ("index.html", "README.md", "robots.txt", "tools/site_lint.py"):
            self.assertIn(must, names)


class NoIndex(unittest.TestCase):
    # Guards: a layout edit deletes the robots meta and the pre-launch page gets indexed.
    def test_missing_meta_is_refused(self):
        page = GOOD_PAGE.replace('<meta name="robots" content="noindex, nofollow">', "")
        found = site_lint.check_noindex(page)
        self.assertEqual(len(found), 1)
        self.assertIn("missing", found[0])

    # Guards: the tag survives but its content is changed to allow indexing.
    def test_meta_that_allows_indexing_is_refused(self):
        page = GOOD_PAGE.replace("noindex, nofollow", "index, follow")
        found = site_lint.check_noindex(page)
        self.assertTrue(any("does not say noindex" in f for f in found), found)

    # Guards: the tag is moved into the body, where crawlers ignore it.
    def test_meta_outside_head_is_refused(self):
        page = '<html><head><title>t</title></head><body><meta name="robots" content="noindex"></body></html>'
        found = site_lint.check_noindex(page)
        self.assertTrue(any("outside <head>" in f for f in found), found)

    # Guards: a second, weaker robots tag is added beside the good one.
    def test_a_second_weaker_meta_is_refused(self):
        page = GOOD_PAGE.replace("<title>", '<meta name="robots" content="all"><title>')
        self.assertTrue(site_lint.check_noindex(page))

    # Guards: the lint being so strict it refuses harmless spelling of the same rule.
    def test_case_and_order_do_not_matter(self):
        page = GOOD_PAGE.replace('name="robots" content="noindex, nofollow"', 'NAME="Robots" CONTENT="NoFollow,NOINDEX"')
        self.assertEqual(site_lint.check_noindex(page), [])


class Robots(unittest.TestCase):
    def test_good_file_passes(self):
        self.assertEqual(site_lint.check_robots(GOOD_ROBOTS), [])
        self.assertEqual(site_lint.check_robots("# keep out\nUser-agent: *   # all\nDisallow: /\n"), [])

    # Guards: robots.txt is deleted.
    def test_missing_file_is_refused(self):
        self.assertTrue(site_lint.check_robots(None))

    # Guards: the rule is emptied, which in robots.txt means "crawl everything".
    def test_empty_disallow_is_refused(self):
        self.assertTrue(site_lint.check_robots("User-agent: *\nDisallow:\n"))

    # Guards: the rule is narrowed to one folder and the page itself opens up.
    def test_partial_disallow_is_refused(self):
        self.assertTrue(site_lint.check_robots("User-agent: *\nDisallow: /private/\n"))

    # Guards: an Allow line is added that opens the site again.
    def test_allow_rule_is_refused(self):
        found = site_lint.check_robots("User-agent: *\nDisallow: /\nAllow: /\n")
        self.assertTrue(any("Allow" in f for f in found), found)

    # Guards: the rule is kept but only for one named crawler, leaving the rest free.
    def test_rule_for_one_crawler_only_is_refused(self):
        self.assertTrue(site_lint.check_robots("User-agent: Googlebot\nDisallow: /\n"))


class Glyphs(unittest.TestCase):
    # Guards: a banned character typed into the README or the page.
    def test_each_literal_glyph_is_refused_with_its_line(self):
        for ch, word in ((EM, "em dash"), (EN, "en dash"), (ELLIPSIS, "ellipsis"), (ARROW, "arrow")):
            found = site_lint.check_glyphs("README.md", "fine\nbad " + ch + " here\n")
            self.assertEqual(len(found), 1, found)
            self.assertIn("README.md:2", found[0])
            self.assertIn(word, found[0])

    # Guards: the same character smuggled onto the page as an HTML character reference.
    def test_character_references_are_refused_in_html(self):
        for ref in ("&mdash;", "&ndash;", "&hellip;", "&rarr;", "&#8212;", "&#x2192;", "&larr;"):
            found = site_lint.check_glyphs("index.html", "<p>a " + ref + " b</p>")
            self.assertEqual(len(found), 1, (ref, found))
            self.assertIn(ref, found[0])

    # Guards: the lint refusing the references the page really uses.
    def test_allowed_references_pass(self):
        self.assertEqual(site_lint.check_glyphs("index.html", "<p>&middot; &times; &amp; &nbsp; &#9874;</p>"), [])

    # Guards: the lint refusing the plain punctuation the house uses in place of the glyphs.
    def test_plain_hyphen_and_ascii_pass(self):
        self.assertEqual(site_lint.check_glyphs("README.md", "a - b, c: d (e) to f.\n"), [])


class HomePath(unittest.TestCase):
    # Guards: a local folder name of the author's machine published on the site.
    def test_home_path_is_refused(self):
        for top in ("Users", "home"):
            line = "see /" + top + "/someone/project/file.md\n"
            self.assertEqual(len(site_lint.check_home_paths("README.md", line)), 1)

    def test_repo_relative_and_tilde_paths_pass(self):
        self.assertEqual(site_lint.check_home_paths("README.md", "see `docs/notes/` or ~/notes\n"), [])


class DecisionCodes(unittest.TestCase):
    # Guards: an internal decision number written into the public README or page,
    # as the README of this repo carried until 2026-12-16.
    def test_decision_number_is_refused_with_its_line(self):
        code = "WS-" + "DDR-" + "106"
        found = site_lint.check_codes("README.md", "fine\nPublished under " + code + " (a marked surface).\n")
        self.assertEqual(len(found), 1, found)
        self.assertIn("README.md:2", found[0])
        self.assertIn(code, found[0])

    # Guards: two numbers on one line counted as one, so fixing the first hides the second.
    def test_every_number_on_a_line_is_reported(self):
        line = "per WS-" + "DDR-" + "107 and WS-" + "DDR-" + "109\n"
        self.assertEqual(len(site_lint.check_codes("index.html", line)), 2)

    # Guards: the lint refusing ordinary words and version numbers that only look similar.
    def test_plain_words_and_versions_pass(self):
        self.assertEqual(site_lint.check_codes("README.md", "v0.1, DDR as a word, ISO-8601, RFC-2119, WS-Security\n"), [])


class WholeRun(unittest.TestCase):
    """The gate reads the exit status, so the exit status is what is proved here."""

    def run_main(self, folder: Path) -> tuple[int, str]:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = site_lint.main(["site_lint.py", str(folder)])
        return code, buf.getvalue()

    def test_clean_site_exits_zero(self):
        with tempfile.TemporaryDirectory() as d:
            code, out = self.run_main(make_site(Path(d)))
            self.assertEqual(code, 0, out)
            self.assertIn("site lint ok", out)

    # Guards: findings are printed but the land goes through because the exit status stayed 0.
    def test_each_broken_site_exits_one(self):
        broken = {
            "no meta": dict(page=GOOD_PAGE.replace('<meta name="robots" content="noindex, nofollow">', "")),
            "open robots": dict(robots="User-agent: *\nDisallow:\n"),
            "no robots file": dict(robots=None),
            "glyph in readme": dict(readme="# site " + EM + " draft\n"),
            "glyph on page": dict(page=GOOD_PAGE.replace("a &middot;", "a &mdash;")),
            "decision number in readme": dict(readme="# site\nPublished under WS-" + "DDR-" + "106.\n"),
        }
        for label, change in broken.items():
            with tempfile.TemporaryDirectory() as d:
                code, out = self.run_main(make_site(Path(d), **change))
                self.assertEqual(code, 1, (label, out))
                self.assertIn("finding(s)", out)

    def test_missing_page_is_a_finding(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "robots.txt").write_text(GOOD_ROBOTS, encoding="utf-8")
            code, out = self.run_main(Path(d))
            self.assertEqual(code, 1)
            self.assertIn("index.html is missing", out)

    def test_a_path_that_is_not_a_folder_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(site_lint.main(["site_lint.py", str(Path(d) / "nope")]), 2)


if __name__ == "__main__":
    unittest.main()
