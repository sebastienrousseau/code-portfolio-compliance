# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""What every check builds on: the Check result, file and git readers, the
gate that combines a check's parts, and the evidence read from a repository."""

from __future__ import annotations

import subprocess
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".tox",
    ".venv",
    "__pycache__",
    "bin",
    "build",
    "dist",
    "node_modules",
    "target",
}


@dataclass(frozen=True)
class Check:
    ok: bool
    evidence: str
    # A requirement whose subject does not exist in the repository (shell
    # completions for a library, a lockfile for a module with no
    # dependencies) is not applicable. It satisfies its tier, is reported
    # separately with its reason, and is left out of the score, so it can
    # never read as a pass.
    not_applicable: str = ""


def exists_any(repo: Path, names: Iterable[str]) -> bool:
    return any((repo / name).exists() for name in names)


def paths_matching(repo: Path, patterns: Iterable[str]) -> list[Path]:
    found: list[Path] = []
    for pattern in patterns:
        found.extend(repo.glob(pattern))
    return sorted(set(found))


def read_text(path: Path, limit: int = 512_000) -> str:
    try:
        with path.open("rb") as handle:
            return handle.read(limit).decode("utf-8", errors="replace")
    except (OSError, ValueError):
        return ""


def has_terms(text: str, *terms: str) -> bool:
    return all(term.lower() in text for term in terms)


def has_any_term(text: str, terms: Iterable[str]) -> bool:
    lowered = text.lower()
    return any(term.lower() in lowered for term in terms)


def git_output(repo: Path, *args: str, timeout: int = 8) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def gate(evidence: str, *parts: tuple[bool, str]) -> Check:
    """Each part is (present, not-applicable reason). The check passes when
    every part is present; it is not applicable when every missing part
    has a reason; otherwise it fails."""
    missing = [reason for present, reason in parts if not present]
    if not missing:
        return Check(True, evidence)
    if all(missing):
        return Check(False, evidence, "; ".join(dict.fromkeys(missing)))
    return Check(False, evidence)


REQ = ""  # a gate part that is always applicable

# Tools that build API documentation from the code, per ecosystem. pydoc is
# Python's own: "API docs build cleanly" (C6.L2) needs no third-party tool.
API_DOC_TOOLS = ("rustdoc", "cargo doc", "sphinx", "mkdocs", "typedoc", "pkgsite", "pydoc", "docc ", "generate-documentation")


@dataclass(frozen=True)
class Evidence:
    """What the checks read from one repository: its files, README and workflows."""

    repo: Path
    text: str  # corpus(): README, manifests and workflows, lowercased
    readme: str
    workflows: str  # every workflow file and what it runs through make, lowercased
    workflow_names: str
    has_workflows: bool

    def exists(self, *names: str) -> bool:
        return exists_any(self.repo, names)

    def is_file(self, name: str) -> bool:
        return (self.repo / name).is_file()

    def is_dir(self, name: str) -> bool:
        return (self.repo / name).is_dir()

    def in_workflows(self, *terms: str) -> bool:
        return has_any_term(self.workflows, terms)

    def anywhere(self, *terms: str) -> bool:
        return has_any_term(self.workflows + self.text, terms)


def gather_evidence(repo: Path, text: str, behind_make: Callable[[Path, str], str]) -> Evidence:
    workflow_paths = paths_matching(repo, [".github/workflows/*.yml", ".github/workflows/*.yaml"])
    workflows = "\n".join(read_text(path) for path in workflow_paths)
    return Evidence(
        repo=repo,
        text=text,
        readme=read_text(repo / "README.md"),
        workflows=f"{workflows}\n{behind_make(repo, workflows)}".lower(),
        workflow_names=" ".join(path.name.lower() for path in workflow_paths),
        has_workflows=bool(workflow_paths),
    )
