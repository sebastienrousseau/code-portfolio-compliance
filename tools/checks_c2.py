# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""C2 Documentation: the L1, L2 and L3 checks of category 2, and the
advisory implementation-plan check reported beside them."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from checks_applicability import Applicability
from checks_common import API_DOC_TOOLS, REQ, Check, Evidence, gate, paths_matching, read_text
from checks_site import manual_on_family_site

MANUAL_DEPLOY = ("pages", "mkdocs", "mdbook", "sphinx", "docusaurus", "vitepress", "hugo", "host: cloudflare", "wrangler")


def documentation_checks(ev: Evidence, na: Applicability) -> dict[str, Check]:
    source = ev.exists("src", "lib", "cmd", "app", "scripts", "Cargo.toml", "pyproject.toml", "package.json", "go.mod", "action.yml", "action.yaml")
    docs_dir = ev.is_dir("docs") or ev.is_dir("doc")
    architecture = ev.exists("ARCHITECTURE.md", "docs/ARCHITECTURE.md", "doc/ARCHITECTURE.md")
    # Websites run on Cloudflare Workers static assets (the owner's rule), so
    # a Workers deploy, direct or through pipelines' docs.yml, counts.
    manual_deploy = docs_dir and (ev.in_workflows(*MANUAL_DEPLOY) or manual_on_family_site(ev.repo, ev.readme))
    adr = any(ev.is_dir(name) for name in ("docs/adr", "docs/adrs", "doc/adr"))
    migration_globs = ["MIGRATION*.md", "docs/*MIGRATION*.md", "doc/*MIGRATION*.md", "docs/migrating/*.md", "docs/migration/*.md"]
    migration = bool(paths_matching(ev.repo, migration_globs))
    link_check = ev.in_workflows("lychee", "linkcheck", "link-check", "markdown-link-check", "check-links", "check-doc-links")
    api_docs = ev.in_workflows(*API_DOC_TOOLS)
    strict_api_docs = api_docs and ev.in_workflows("warnings", "-d warnings", "deny(warnings)", "missing_docs")
    return {
        "C2.L1": Check(bool(ev.readme and source), "README + source/documentation surface"),
        "C2.L2": Check(bool(docs_dir and manual_deploy and architecture), "docs root + deployed manual CI + ARCHITECTURE.md"),
        "C2.L3": gate("ADRs + link CI + migration guide + strict API docs", (adr, REQ), (link_check, REQ), (migration, REQ), (strict_api_docs, na.api)),
    }


# --- the implementation plan: advisory under C2 (decisions D5 and D8) --------
# Reported beside the 24 checks, never one of them, so it moves no tier. The
# shape is IMPLEMENTATION-PLAN-TEMPLATE.md in sebastienrousseau/standards.

PLAN_FILE = "docs/IMPLEMENTATION-PLAN.md"
PLAN_SECTIONS = (
    "Status",
    "Decisions",
    "Snapshot",
    "Commercial Lens",
    "Scored Audit",
    "Findings",
    "The Plan",
    "Risks and Trade-offs",
    "Not to Build",
    "Definition of Done",
    "Method and Evidence",
    "Family Members",
    "Sources",
    "Plan History",
)
EXPECTED_HEADINGS = tuple(f"{number}. {title}" for number, title in enumerate(PLAN_SECTIONS, 1))
# D8: an incubator writes these in full and may cut the rest to one line;
# a standard or core plan cuts a section to one line only to say it does
# not apply ("This section does not apply: <reason>.").
INCUBATOR_FULL = {1, 2, 6, 10, 11}
NOT_APPLICABLE = "This section does not apply:"
FRESH_DAYS = 30

HTML_COMMENT = re.compile(r"(?s)<!--.*?-->")
H1 = re.compile(r"(?m)^# (.+?)\s*$")
H2 = re.compile(r"(?m)^## (.+?)\s*$")
NUMBERED = re.compile(r"^\d+\. ")
AS_OF = re.compile(r"(?m)^\|\s*As of\s*\|\s*([^|]*?)\s*\|")
MADE_TABLE = re.compile(r"(?ms)^### Made\s*$(.*)")
# A family member's pointer: no numbered sections, and a link whose text is
# the lead's plan title and whose target is the lead's plan on GitHub.
POINTER_LINK = re.compile(r"\[([^\]\n]+?) - Plan\]\(https://github\.com/[^/\s)]+/([^/\s)]+)/blob/[^\s)]+/docs/IMPLEMENTATION-PLAN\.md\)")


def _sections(text: str) -> dict[str, str]:
    """Each H2 heading and the text under it, up to the next H2."""
    parts = H2.split(text)
    return dict(zip(parts[1::2], (part.strip() for part in parts[2::2]), strict=True))


def _section_issues(sections: dict[str, str]) -> list[str]:
    numbered = [heading for heading in sections if NUMBERED.match(heading)]
    issues = [f"missing section: ## {heading}" for heading in EXPECTED_HEADINGS if heading not in sections]
    if not issues and tuple(numbered) != EXPECTED_HEADINGS:
        issues.append("sections are not numbered 1 to 14 in the template's order")
    return issues


def _short_issue(number: int, content: str, criticality: str) -> str:
    """As _short_error in standards' scripts/check_plan.py: a section of one line or none is short."""
    if len([line for line in content.splitlines() if line.strip()]) > 1:
        return ""
    if criticality == "incubator":
        return f"section {number} is required in full, even for an incubator" if number in INCUBATOR_FULL else ""
    return "" if NOT_APPLICABLE in content else f"section {number} has one line; a {criticality} plan writes every section"


def _depth_issues(sections: dict[str, str], criticality: str) -> list[str]:
    found = ((number, sections[heading]) for number, heading in enumerate(EXPECTED_HEADINGS, 1) if heading in sections)
    return [issue for number, content in found if (issue := _short_issue(number, content, criticality))]


def _as_of(text: str, today: date) -> tuple[str | None, bool, list[str]]:
    match = AS_OF.search(text)
    try:
        as_of = date.fromisoformat(match[1]) if match else None
    except ValueError:
        return match[1], False, [f"As of {match[1]!r} is not an ISO 8601 date"]
    if as_of is None:
        return None, False, ["no As of date (| As of | YYYY-MM-DD |)"]
    if not 0 <= (today - as_of).days <= FRESH_DAYS:
        return as_of.isoformat(), False, [f"As of {as_of} is more than {FRESH_DAYS} days before {today}"]
    return as_of.isoformat(), True, []


def _adr_issues(sections: dict[str, str], criticality: str) -> list[str]:
    made = MADE_TABLE.search(sections.get(EXPECTED_HEADINGS[1], ""))
    if criticality != "core" or (made and "docs/adr/" in made[1]):
        return []
    return ["no ADR link (docs/adr/) in section 2's Made table (core)"]


def _plan_result(kind: str | None, issues: list[str], **fields: object) -> dict[str, object]:
    base = {"as_of": None, "fresh": None, "sections": 0, "lead": None}
    return {"category": "C2", "advisory": True, "ok": not issues, "present": kind is not None, "kind": kind, **base, **fields, "issues": issues}


def plan_status(repo: Path, criticality: str, today: date) -> dict[str, object]:
    """The advisory plan check: present, titled, all 14 sections, fresh, deep enough for its criticality."""
    text = HTML_COMMENT.sub("", read_text(repo / PLAN_FILE))
    if not text.strip():
        return _plan_result(None, [f"{PLAN_FILE} is missing"])
    sections = _sections(text)
    pointer = POINTER_LINK.search(text)
    if pointer and pointer[1] == pointer[2] and not any(NUMBERED.match(heading) for heading in sections):
        issues = [] if pointer[1] != repo.name else ["a pointer must name another repository's plan"]
        return _plan_result("pointer", issues, lead=pointer[1])
    title = H1.search(text)
    issues = [] if title and title[1] == f"{repo.name} - Plan" else [f"title is not '# {repo.name} - Plan'"]
    as_of, fresh, date_issues = _as_of(text, today)
    issues += _section_issues(sections) + date_issues + _depth_issues(sections, criticality) + _adr_issues(sections, criticality)
    found = sum(heading in sections for heading in EXPECTED_HEADINGS)
    return _plan_result("plan", issues, as_of=as_of, fresh=fresh, sections=found)
