#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Build the static manual: docs/*.md as HTML, the pydoc API pages, a 404 page.

Usage: build_manual.py [OUTPUT]   (default: build/site)

Standard library only. The converter covers the Markdown these docs use:
headings, paragraphs, bullet and numbered lists, fenced code, tables,
inline code, bold and links. It reads only this repository's own files, so
it is not fuzzed; any HTML in them is escaped, never passed through.
"""

from __future__ import annotations

import html
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

import api_docs

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
REPO_URL = "https://github.com/sebastienrousseau/code-portfolio-compliance/blob/main/"
FOOTER = '<footer><p>© {year} <a href="https://sebastienrousseau.com/" rel="author">Sebastien Rousseau</a></p></footer>'
NAV = '<nav><a href="/">Manual</a> · <a href="/api/index.html">API</a></nav>'
COMMENT = re.compile(r"(?s)<!--.*?-->\n?")
INLINE = re.compile(r"`([^`]+)`|\*\*(.+?)\*\*|\[([^\]]+)\]\(([^)\s]+)\)")
HEADING = re.compile(r"^(#{1,6}) (.+)$")
ITEM = re.compile(r"^\s*([-*]|\d+\.) (.+)$")
FENCE = "```"


def href(target: str, here: Path) -> str:
    """A docs/*.md link becomes its page; another repository file, its GitHub view."""
    if re.match(r"[a-z]+:|#", target):
        return target
    path, _, anchor = target.partition("#")
    resolved = (here.parent / path).resolve()
    suffix = f"#{anchor}" if anchor else ""
    if resolved.parent == DOCS and resolved.suffix == ".md":
        return f"{resolved.stem}.html{suffix}"
    try:
        return REPO_URL + resolved.relative_to(ROOT).as_posix() + suffix
    except ValueError:
        return target


def inline(text: str, here: Path) -> str:
    out, last = [], 0
    for match in INLINE.finditer(text):
        code, bold, label, target = match.groups()
        out.append(html.escape(text[last : match.start()]))
        if code is not None:
            out.append(f"<code>{html.escape(code)}</code>")
        elif bold is not None:
            out.append(f"<strong>{inline(bold, here)}</strong>")
        else:
            out.append(f'<a href="{html.escape(href(target, here))}">{inline(label, here)}</a>')
        last = match.end()
    return "".join(out) + html.escape(text[last:])


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"[`'*]", "", text.lower())).strip("-")


def is_table(line: str) -> bool:
    return line.lstrip().startswith("|")


def is_fence(line: str) -> bool:
    return line.lstrip().startswith(FENCE)


def heading(lines: list[str], i: int, here: Path) -> tuple[str, int]:
    marks, text = HEADING.match(lines[i]).groups()
    level = len(marks)
    return f'<h{level} id="{slug(text)}">{inline(text, here)}</h{level}>', i + 1


def fence(lines: list[str], i: int, here: Path) -> tuple[str, int]:
    end = next((j for j in range(i + 1, len(lines)) if is_fence(lines[j])), len(lines))
    return f"<pre><code>{html.escape(chr(10).join(lines[i + 1 : end]))}</code></pre>", end + 1


def table(lines: list[str], i: int, here: Path) -> tuple[str, int]:
    end = next((j for j in range(i, len(lines)) if not is_table(lines[j])), len(lines))
    rows = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines[i:end]]
    head = "".join(f"<th>{inline(cell, here)}</th>" for cell in rows[0])
    body = ["<tr>" + "".join(f"<td>{inline(cell, here)}</td>" for cell in row) + "</tr>" for row in rows[2:]]
    return "\n".join(["<table>", f"<tr>{head}</tr>", *body, "</table>"]), end


def continues(lines: list[str], i: int) -> bool:
    """An indented line carries on the item; a blank line before another item keeps the list."""
    line = lines[i]
    if line.strip():
        return line.startswith(" ") and not (is_table(line) or is_fence(line))
    return i + 1 < len(lines) and ITEM.match(lines[i + 1]) is not None


def listing(lines: list[str], i: int, here: Path) -> tuple[str, int]:
    tag = "ul" if ITEM.match(lines[i])[1] in "-*" else "ol"
    items: list[str] = []
    while i < len(lines) and (ITEM.match(lines[i]) or continues(lines, i)):
        item = ITEM.match(lines[i])
        if item:
            items.append(item[2])
        elif lines[i].strip():
            items[-1] += " " + lines[i].strip()
        i += 1
    return "\n".join([f"<{tag}>", *(f"<li>{inline(item, here)}</li>" for item in items), f"</{tag}>"]), i


BLOCKS = ((HEADING.match, heading), (is_fence, fence), (is_table, table), (ITEM.match, listing))


def starts_block(line: str) -> bool:
    return any(test(line) for test, _ in BLOCKS)


def paragraph(lines: list[str], i: int, here: Path) -> tuple[str, int]:
    end = next((j for j in range(i + 1, len(lines)) if not lines[j].strip() or starts_block(lines[j])), len(lines))
    return f"<p>{inline(' '.join(line.strip() for line in lines[i:end]), here)}</p>", end


def blocks(lines: list[str], here: Path) -> str:
    out, i = [], 0
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        render = next((render for test, render in BLOCKS if test(lines[i])), paragraph)
        text, i = render(lines, i, here)
        out.append(text)
    return "\n".join(out)


def convert(text: str, here: Path) -> tuple[str, str]:
    """The page title (its first H1) and its HTML body."""
    lines = COMMENT.sub("", text).splitlines()
    title = next((match[2] for match in map(HEADING.match, lines) if match and match[1] == "#"), here.stem)
    return title, blocks(lines, here)


def page(title: str, body: str, head: str = "") -> str:
    year = datetime.now(UTC).year
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"{head}<title>{html.escape(title)} | code-portfolio-compliance</title>\n</head>\n<body>\n"
        f"{NAV}\n<main>\n{body}\n</main>\n{FOOTER.format(year=year)}\n</body>\n</html>\n"
    )


def api_pages(out: Path) -> None:
    """pydoc's pages for tools/, each given the footer."""
    if api_docs.main(sorted((ROOT / "tools").glob("*.py")), out) != 0:
        raise SystemExit("manual: the API pages did not build")
    footer = FOOTER.format(year=datetime.now(UTC).year)
    for path in out.glob("*.html"):
        path.write_text(path.read_text(encoding="utf-8").replace("</body>", f"{footer}\n</body>"), encoding="utf-8")


def build(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    links = []
    for source in sorted(DOCS.glob("*.md")):
        title, body = convert(source.read_text(encoding="utf-8"), source)
        (out / f"{source.stem}.html").write_text(page(title, body), encoding="utf-8")
        links.append(f'<li><a href="{source.stem}.html">{html.escape(title)}</a></li>')
    intro = "<p>The manual of the portfolio compliance audit. The API reference is generated with pydoc.</p>"
    index = "\n".join(["<h1>code-portfolio-compliance</h1>", intro, "<ul>", *links, "</ul>"])
    (out / "index.html").write_text(page("Manual", index), encoding="utf-8")
    missing = '<h1>Page not found</h1>\n<p>This page is not in the manual. <a href="/">Go to the start</a>.</p>'
    (out / "404.html").write_text(page("Page not found", missing, '<meta name="robots" content="noindex">\n'), encoding="utf-8")
    api_pages(out / "api")
    print(f"manual: {len(links)} pages, the API and a 404 page written to {out}")


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "site")
