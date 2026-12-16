# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""make manual: docs/*.md to HTML with the standard library, the pydoc API
pages, a 404 page, and the author link on every page (AGENTS.md 7.1.2)."""

import build_manual as manual

HERE = manual.DOCS / "PAGE.md"
AUTHOR = '<a href="https://sebastienrousseau.com/" rel="author">Sebastien Rousseau</a>'


def render(text: str) -> str:
    return manual.blocks(text.splitlines(), HERE)


def test_inline_code_bold_and_escaping():
    assert manual.inline("a `<b>` and **bold** <script>", HERE) == "a <code>&lt;b&gt;</code> and <strong>bold</strong> &lt;script&gt;"


def test_links_to_docs_become_pages_and_others_point_at_github():
    assert manual.inline("[plan](PLAN-CHECK.md#pointer)", HERE) == '<a href="PLAN-CHECK.html#pointer">plan</a>'
    assert manual.inline("[log](../CHANGELOG.md)", HERE) == f'<a href="{manual.REPO_URL}CHANGELOG.md">log</a>'
    assert manual.inline("[site](https://example.com/a?b=1&c=2)", HERE) == '<a href="https://example.com/a?b=1&amp;c=2">site</a>'
    assert manual.inline("[`code`](#here)", HERE) == '<a href="#here"><code>code</code></a>'


def test_headings_get_anchors():
    assert render("## A Plan's pointer") == '<h2 id="a-plans-pointer">A Plan&#x27;s pointer</h2>'


def test_paragraphs_join_their_lines():
    assert render("one\ntwo\n\nthree") == "<p>one two</p>\n<p>three</p>"


def test_lists_keep_continuation_lines():
    assert render("- a\n  more\n- b") == "<ul>\n<li>a more</li>\n<li>b</li>\n</ul>"
    assert render("1. a\n2. b") == "<ol>\n<li>a</li>\n<li>b</li>\n</ol>"


def test_a_table_nested_under_a_list_item_ends_the_list():
    out = render("1. item\n\n   | A | B |\n   | :--- | --- |\n   | `x` | y |")
    assert out == "<ol>\n<li>item</li>\n</ol>\n<table>\n<tr><th>A</th><th>B</th></tr>\n<tr><td><code>x</code></td><td>y</td></tr>\n</table>"


def test_fenced_code_is_escaped_verbatim():
    assert render('```json\n{"a": "<b>"}\n  indented\n```') == "<pre><code>{&quot;a&quot;: &quot;&lt;b&gt;&quot;}\n  indented</code></pre>"


def test_comments_are_dropped():
    assert manual.convert("<!-- SPDX -->\n# Title\n", HERE) == ("Title", '<h1 id="title">Title</h1>')


def test_the_site_has_every_page_the_api_and_a_404(tmp_path):
    manual.build(tmp_path)
    pages = {path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*.html")}
    assert {"index.html", "404.html", "ARCHITECTURE.html", "PLAN-CHECK.html", "api/index.html", "api/checks_c2.html"} <= pages
    assert "noindex" in (tmp_path / "404.html").read_text()
    for path in tmp_path.rglob("*.html"):
        assert AUTHOR in path.read_text(), path
