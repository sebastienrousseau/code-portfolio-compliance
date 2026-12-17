# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""The advisory implementation-plan check (C2, decisions D5 and D8): the
plan's title, its 14 sections, its freshness and its depth by criticality."""

import json
from datetime import date
from pathlib import Path

import audit_compliance as audit
import compliance_checks as checks
import compliance_report as report
import pytest

TODAY = date(2026, 12, 16)
SECTIONS = [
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
]
SHORT = "This section does not apply: an internal tool with one maintainer."
POINTER = "# demo-mcp - Plan\n\nCovered by [demo - Plan](https://github.com/someone/demo/blob/main/docs/IMPLEMENTATION-PLAN.md).\n"


def body(number: int, short: set[int], adr: bool, plain: set[int] = frozenset()) -> str:
    if number in short:
        return SHORT
    if number in plain:
        return "Nothing yet."
    if number == 2:
        made = "| D1 | Keep the CLI | 2026-12-01 | [ADR 1](docs/adr/0001-cli.md) |" if adr else "| D1 | Keep the CLI | 2026-12-01 | none |"
        return f"### Open\n\nNone.\n\n### Made\n\n| ID | Decision | Date | Effect on the Plan |\n| --- | --- | --- | --- |\n{made}"
    return f"Content of section {number}.\n\nMore detail."


def plan_text(name="demo", as_of="2026-12-10", count=14, short=frozenset(), adr=False, order=None, plain=frozenset()) -> str:
    head = f"# {name} - Plan\n\n<!-- a comment -->\n\n| Field | Value |\n| --- | --- |\n| Status | Accepted |\n| As of | {as_of} |\n\n"
    numbers = order or range(1, count + 1)
    return head + "\n\n".join(f"## {n}. {SECTIONS[n - 1]}\n\n{body(n, short, adr, plain)}" for n in numbers) + "\n"


def repo_with(tmp_path: Path, text: str | None, name: str = "demo") -> Path:
    repo = tmp_path / name
    (repo / "docs").mkdir(parents=True)
    if text is not None:
        (repo / "docs" / "IMPLEMENTATION-PLAN.md").write_text(text)
    return repo


def status(tmp_path, text, criticality="standard", name="demo"):
    return checks.plan_status(repo_with(tmp_path, text, name), criticality, TODAY)


def test_a_complete_fresh_plan_passes(tmp_path):
    plan = status(tmp_path, plan_text())
    assert plan == {
        "category": "C2",
        "advisory": True,
        "ok": True,
        "present": True,
        "kind": "plan",
        "as_of": "2026-12-10",
        "fresh": True,
        "sections": 14,
        "lead": None,
        "issues": [],
    }


def test_a_missing_plan_fails(tmp_path):
    plan = status(tmp_path, None)
    assert (plan["ok"], plan["present"], plan["kind"], plan["sections"]) == (False, False, None, 0)
    assert plan["issues"] == ["docs/IMPLEMENTATION-PLAN.md is missing"]


def test_a_plan_with_13_sections_fails(tmp_path):
    plan = status(tmp_path, plan_text(count=13))
    assert plan["sections"] == 13
    assert plan["issues"] == ["missing section: ## 14. Plan History"]


def test_sections_out_of_order_fail(tmp_path):
    plan = status(tmp_path, plan_text(order=[2, 1, *range(3, 15)]))
    assert plan["issues"] == ["sections are not numbered 1 to 14 in the template's order"]


def test_a_stale_as_of_fails(tmp_path):
    plan = status(tmp_path, plan_text(as_of="2026-11-15"))
    assert (plan["fresh"], plan["as_of"]) == (False, "2026-11-15")
    assert plan["issues"] == ["As of 2026-11-15 is more than 30 days before 2026-12-16"]


def test_as_of_30_days_back_is_still_fresh(tmp_path):
    assert status(tmp_path, plan_text(as_of="2026-11-16"))["fresh"]


def test_a_plan_without_as_of_fails(tmp_path):
    plan = status(tmp_path, plan_text().replace("| As of | 2026-12-10 |\n", ""))
    assert (plan["fresh"], plan["as_of"]) == (False, None)
    assert plan["issues"] == ["no As of date (| As of | YYYY-MM-DD |)"]


def test_the_title_names_the_repository(tmp_path):
    plan = status(tmp_path, plan_text(name="other"))
    assert plan["issues"] == ["title is not '# demo - Plan'"]


def test_a_pointer_to_the_lead_plan_passes(tmp_path):
    plan = status(tmp_path, POINTER, name="demo-mcp")
    assert (plan["ok"], plan["kind"], plan["lead"], plan["sections"], plan["fresh"]) == (True, "pointer", "demo", 0, None)


def test_a_pointer_to_itself_fails(tmp_path):
    plan = status(tmp_path, POINTER, name="demo")
    assert plan["kind"] == "pointer"
    assert plan["issues"] == ["a pointer must name another repository's plan"]


# Depth by criticality (decision D8), as scripts/check_plan.py in
# sebastienrousseau/standards (_short_error): a section of one line or none
# is short. An incubator may shorten any section but 1, 2, 6, 10 and 11, with
# or without the template's wording; a standard or core plan may shorten a
# section only to "This section does not apply: <reason>.".
OPTIONAL = {3, 4, 5, 7, 8, 9, 12, 13, 14}


@pytest.mark.parametrize("form", ["short", "plain"])
def test_an_incubator_may_shorten_the_optional_sections(tmp_path, form):
    assert status(tmp_path, plan_text(**{form: OPTIONAL}), criticality="incubator")["ok"]


@pytest.mark.parametrize("form", ["short", "plain"])
def test_an_incubator_keeps_its_required_sections_in_full(tmp_path, form):
    plan = status(tmp_path, plan_text(**{form: {6, 11}}), criticality="incubator")
    assert plan["issues"] == ["section 6 is required in full, even for an incubator", "section 11 is required in full, even for an incubator"]


@pytest.mark.parametrize("criticality", ["standard", "core", "unclassified"])
def test_a_standard_plan_may_mark_a_section_as_not_applying(tmp_path, criticality):
    assert status(tmp_path, plan_text(short=OPTIONAL | {1, 2, 6, 10, 11}, adr=False), criticality=criticality)["issues"] == (
        ["no ADR link (docs/adr/) in section 2's Made table (core)"] if criticality == "core" else []
    )


@pytest.mark.parametrize("criticality", ["standard", "core", "unclassified"])
def test_a_standard_plan_may_not_shorten_an_applicable_section(tmp_path, criticality):
    plan = status(tmp_path, plan_text(plain={12}, adr=True), criticality=criticality)
    assert plan["issues"] == [f"section 12 has one line; a {criticality} plan writes every section"]


def test_an_empty_section_is_short(tmp_path):
    text = plan_text().replace("Content of section 13.\n\nMore detail.", "")
    assert status(tmp_path / "incubator", text, criticality="incubator")["ok"]
    assert status(tmp_path / "standard", text)["issues"] == ["section 13 has one line; a standard plan writes every section"]


def test_a_core_plan_without_an_adr_link_fails(tmp_path):
    plan = status(tmp_path, plan_text(), criticality="core")
    assert plan["issues"] == ["no ADR link (docs/adr/) in section 2's Made table (core)"]


def test_a_core_plan_with_an_adr_link_passes(tmp_path):
    assert status(tmp_path, plan_text(adr=True), criticality="core")["ok"]


def test_the_plan_is_advisory_and_never_moves_the_tier(tmp_path):
    repo = repo_with(tmp_path, None)
    result = audit.audit_repository(repo, tmp_path, {repo}, today=TODAY)
    assert result["plan"]["ok"] is False
    assert not any(key.startswith("C2.") and "plan" in key.lower() for key in result["checks"])
    assert len(result["checks"]) == 24


def test_the_report_counts_plans_and_carries_schema_3(tmp_path):
    plans = [{"present": True, "ok": True}, {"present": True, "ok": False}, {"present": False, "ok": False}]
    results = [{**RESULT, "path": f"Public/{n}", "plan": plan} for n, plan in enumerate(plans)]
    report.write_reports(results, tmp_path, tmp_path)
    assert json.loads((tmp_path / "audit.json").read_text())["schema_version"] == 3
    assert "- Implementation plans (C2, advisory): **1** pass, **2** present, of **3**" in (tmp_path / "README.md").read_text()


RESULT = {
    "path": "",
    "ecosystem": "python",
    "target_tier": "L1",
    "criticality": "incubator",
    "owner": "me",
    "candidate_tier": "L1",
    "score_percent": 50,
    "readme_template": "pass",
    "dirty": False,
    "embedded": False,
    "fork_or_vendor": False,
    "safe_rewrite": True,
    "missing_target_signals": [],
}


def test_an_as_of_that_is_not_a_date_fails(tmp_path):
    plan = status(tmp_path, plan_text(as_of="next week"))
    assert (plan["fresh"], plan["as_of"]) == (False, "next week")
    assert plan["issues"] == ["As of 'next week' is not an ISO 8601 date"]
