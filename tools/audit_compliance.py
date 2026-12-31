#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Statically audit repositories against the workspace compliance matrix.

The report is intentionally conservative: it records discoverable repository and
CI signals, but it does not turn a static match into a claim that a workflow has
passed. Generated reports are evidence for remediation and manual verification.
"""

from __future__ import annotations

import argparse
import importlib
import importlib.util
import os
import re
import sys
from collections.abc import Iterable
from datetime import UTC, date, datetime
from pathlib import Path

__version__ = "0.0.7"  # the version in pyproject.toml; a test compares them


def _load_sibling(name: str):
    """Import a module that sits next to this script, also under ``python -I`` (no script dir on sys.path)."""
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError:
        path = Path(__file__).resolve().with_name(f"{name}.py")
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        return module


# In dependency order: under -I each module's own sibling imports are then
# found in sys.modules, where _load_sibling put the modules before it.
SIBLINGS = (
    "checks_common",
    "checks_make",
    "checks_site",
    "checks_swift",
    "checks_applicability",
    *(f"checks_c{n}" for n in range(1, 9)),
    "compliance_checks",
    "compliance_report",
)
_modules = {name: _load_sibling(name) for name in SIBLINGS}
_checks = _modules["compliance_checks"]
write_reports = _modules["compliance_report"].write_reports
SKIP_DIRS = _checks.SKIP_DIRS
Check = _checks.Check
checks_for = _checks.checks_for
exists_any = _checks.exists_any
git_output = _checks.git_output
has_any_term = _checks.has_any_term
has_terms = _checks.has_terms
paths_matching = _checks.paths_matching
read_text = _checks.read_text

README_HEADINGS = [
    "Contents",
    "Install",
    "Requirements",
    "Quick Start",
    "The {project} ecosystem",
    "Capabilities at a glance",
    "Ecosystem comparison",
    "Benchmarks",
    "Features",
    "Configuration",
    "Examples",
    "When not to use {project}",
    "Development",
    "Security",
    "Documentation",
    "Stability guarantees",
    "License",
]

CATEGORY_NAMES = {
    1: "Identity & README",
    2: "Documentation",
    3: "Build & Install UX",
    4: "Releases & Binaries",
    5: "Packaging",
    6: "CI Quality Gates",
    7: "Supply Chain",
    8: "Community",
}


def corpus(repo: Path) -> str:
    paths = [
        repo / "README.md",
        repo / "Cargo.toml",
        repo / "pyproject.toml",
        repo / "package.json",
        repo / "go.mod",
        repo / "Makefile",
        repo / "GNUmakefile",
    ]
    paths += paths_matching(repo, [".github/workflows/*.yml", ".github/workflows/*.yaml"])
    return "\n".join(read_text(path) for path in paths if path.is_file()).lower()


def discover_repositories(roots: Iterable[Path]) -> list[Path]:
    repositories: set[Path] = set()
    for root in roots:
        if not root.exists():
            continue
        for current, dirs, files in os.walk(root):
            current_path = Path(current)
            if ".git" in dirs or ".git" in files:
                repositories.add(current_path.resolve())
            dirs[:] = [name for name in dirs if name not in SKIP_DIRS]
    return sorted(repositories)


def find_workspace_root(start: Path) -> Path:
    """Find the portfolio root without requiring tooling at workspace top level."""
    for candidate in (start, *start.parents):
        if all((candidate / name).is_dir() for name in ("Forks", "Private", "Public", "Work")):
            return candidate
    raise RuntimeError("could not locate a workspace containing Forks, Private, Public, and Work")


def infer_ecosystem(repo: Path) -> str:
    markers = [
        ("Rust", ["Cargo.toml"]),
        ("Python", ["pyproject.toml", "setup.py", "setup.cfg"]),
        ("Node.js / TypeScript", ["package.json"]),
        ("Go", ["go.mod"]),
        ("Swift", ["Package.swift"]),
        ("Ruby", ["Gemfile", "*.gemspec"]),
        ("PHP", ["composer.json"]),
        ("C / C++", ["CMakeLists.txt", "meson.build"]),
    ]
    for label, names in markers:
        if any(list(repo.glob(name)) for name in names):
            return label
    return "Other"


def parse_declaration(repo: Path, relative: str) -> tuple[str, str, str]:
    return declaration_from_text(read_text(repo / ".compliance.yml", 32_000), relative)


def declaration_from_text(declaration: str, relative: str) -> tuple[str, str, str]:
    """Tier, criticality and owner from a `.compliance.yml` text, with defaults."""
    values: dict[str, str] = {}
    for key in ("tier", "criticality", "owner"):
        match = re.search(rf"(?m)^\s*{key}\s*:\s*['\"]?([^#'\"\n]+)", declaration)
        if match:
            values[key] = match.group(1).strip()

    portfolio = relative.split("/", 1)[0]
    default_tier = "L1" if portfolio in {"Private", "Forks"} else "L2"
    tier = values.get("tier", default_tier).upper()
    if tier not in {"L1", "L2", "L3"}:
        tier = default_tier
    criticality = values.get("criticality", "unclassified").lower()
    if criticality not in {"incubator", "standard", "core", "unclassified"}:
        criticality = "unclassified"
    return tier, criticality, values.get("owner", "")


# The template's variables are {{UPPER_SNAKE_CASE}}. Braces inside code
# (a Go composite literal, JSON, a GitHub Actions ${{ expression }}) are
# content, not an unresolved variable.
UNRESOLVED_TOKEN = re.compile(r"\{\{\s*[A-Z][A-Z0-9_]*\s*\}\}")
FENCED_CODE = re.compile(r"(?ms)^[ \t]*(```|~~~).*?^[ \t]*\1[ \t]*$")
INLINE_CODE = re.compile(r"`[^`\n]*`")


def strip_code(text: str) -> str:
    return INLINE_CODE.sub("", FENCED_CODE.sub("", text))


README_STRUCTURE = [
    "<!-- SPDX-License-Identifier:",
    '<p align="center">',
    '<h1 align="center">',
    "ossf-scorecard",
]
PROJECT_H1 = re.compile(r'<h1 align="center">([^<]+)</h1>')


def readme_blocking_issue(text: str) -> str:
    """The first problem that stops the template check, or "" when there is none."""
    if not text:
        return "README.md missing or unreadable"
    if UNRESOLVED_TOKEN.search(strip_code(text)):
        return "unresolved template variables"
    if not PROJECT_H1.search(text):
        return "centered project h1 missing"
    return ""


def heading_issues(text: str) -> list[str]:
    """Differences between the README's level-2 headings and the template's."""
    project = PROJECT_H1.search(text).group(1).strip()
    actual = re.findall(r"(?m)^## ([^\n]+)$", text)
    required = [heading.format(project=project) for heading in README_HEADINGS]
    if actual == required:
        return []
    issues = [f"missing heading: {heading}" for heading in required if heading not in actual]
    issues += [f"unexpected heading: {heading}" for heading in actual if heading not in required]
    return issues or ["required headings are out of order"]


def readme_template_status(repo: Path) -> tuple[bool, list[str]]:
    text = read_text(repo / "README.md")
    blocking = readme_blocking_issue(text)
    if blocking:
        return False, [blocking]
    issues = heading_issues(text)
    if issues:
        return False, issues
    missing_structure = [signal for signal in README_STRUCTURE if signal not in text]
    return (not missing_structure, [f"missing structure: {item}" for item in missing_structure])


def candidate_tier(checks: dict[str, Check]) -> str:
    achieved = "L0"
    for level in range(1, 4):
        required = [check.ok or bool(check.not_applicable) for key, check in checks.items() if int(key[-1]) <= level]
        if required and all(required):
            achieved = f"L{level}"
        else:
            break
    return achieved


VENDORED_PARTS = {"vendor", "vendors", "third_party", "tests", "fixtures"}


def rewrite_safety(repo: Path, root: Path, repo_set: set[Path]) -> dict[str, bool]:
    """Whether the README may be rewritten automatically: clean, not embedded, not a fork or vendored."""
    relative = repo.relative_to(root)
    dirty = bool(git_output(repo, "status", "--porcelain", "--untracked-files=normal", timeout=10))
    embedded = any(parent in repo_set for parent in repo.parents)
    fork_or_vendor = relative.as_posix().startswith("Forks/") or bool(set(relative.parts) & VENDORED_PARTS)
    return {"dirty": dirty, "embedded": embedded, "fork_or_vendor": fork_or_vendor, "safe_rewrite": not (dirty or embedded or fork_or_vendor)}


def score(checks: dict[str, Check]) -> dict[str, int]:
    """Passed and applicable signal counts; n/a checks are left out of the score."""
    passed = sum(check.ok for check in checks.values())
    applicable = sum(not check.not_applicable for check in checks.values())
    return {
        "signals_passed": passed,
        "signals_total": applicable,
        "signals_not_applicable": len(checks) - applicable,
        "score_percent": round(100 * passed / applicable) if applicable else 100,
    }


def missing_signals(checks: dict[str, Check], target: str) -> list[str]:
    """The failing, applicable checks at or below the target tier."""
    level = int(target[-1])
    return [f"{key} ({check.evidence})" for key, check in checks.items() if int(key[-1]) <= level and not check.ok and not check.not_applicable]


def audit_repository(repo: Path, root: Path, repo_set: set[Path], today: date | None = None) -> dict[str, object]:
    relative = repo.relative_to(root).as_posix()
    checks = checks_for(repo, corpus(repo))
    target, criticality, owner = parse_declaration(repo, relative)
    profile = _checks.profile_reason(repo)
    template_ok, template_issues = (False, [profile]) if profile else readme_template_status(repo)
    safety = rewrite_safety(repo, root, repo_set)
    return {
        "path": relative,
        "ecosystem": infer_ecosystem(repo),
        "target_tier": target,
        "criticality": criticality,
        "owner": owner,
        "candidate_tier": candidate_tier(checks),
        **score(checks),
        "readme_template": "n/a" if profile else ("pass" if template_ok else "fail"),
        "readme_issues": template_issues,
        **safety,
        "missing_target_signals": missing_signals(checks, target),
        "checks": {key: ("n/a" if check.not_applicable else check.ok) for key, check in checks.items()},
        "not_applicable": {key: check.not_applicable for key, check in checks.items() if check.not_applicable},
        "plan": _checks.plan_status(repo, criticality, today or datetime.now(UTC).date()),
    }


def build_parser() -> argparse.ArgumentParser:
    """The command line; `make man` builds the manual page from it."""
    parser = argparse.ArgumentParser(prog="audit-compliance", description=__doc__)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--root", type=Path, default=None, help="workspace root (default: the nearest parent holding Forks, Private, Public and Work)")
    parser.add_argument(
        "--output", type=Path, default=None, help="folder for the reports (default: reports beside the folder of this program; name one when it is installed)"
    )
    parser.add_argument(
        "--roots", nargs="*", default=["Public", "Private", "Work", "Forks"], help="folders in the workspace to look into (default: Public Private Work Forks)"
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    script_path = Path(__file__).resolve()

    try:
        root = (args.root or find_workspace_root(script_path.parent)).resolve()
    except RuntimeError as exc:
        parser.error(f"{exc}; pass --root")
    output = (args.output or script_path.parents[1] / "reports").resolve()
    repositories = discover_repositories(root / name for name in args.roots)
    repo_set = set(repositories)
    results = [audit_repository(repo, root, repo_set) for repo in repositories]
    write_reports(results, output, root)
    print(f"Audited {len(results)} repositories; reports written to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
