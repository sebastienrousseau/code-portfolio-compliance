# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""The 24 compliance checks, one module per category of the matrix
(checks_c1.py ... checks_c8.py), built on the evidence in checks_common.py
and the not-applicable reasons in checks_applicability.py."""

from __future__ import annotations

from pathlib import Path

from checks_applicability import applicability, profile_reason
from checks_c1 import identity_checks
from checks_c2 import documentation_checks, plan_status
from checks_c3 import build_checks
from checks_c4 import release_checks
from checks_c5 import packaging_checks
from checks_c6 import ci_checks
from checks_c7 import supply_chain_checks
from checks_c8 import community_checks
from checks_common import SKIP_DIRS, Check, exists_any, gather_evidence, git_output, has_any_term, has_terms, paths_matching, read_text
from checks_make import commands_behind_make

__all__ = [
    "SKIP_DIRS",
    "Check",
    "applicability",
    "checks_for",
    "exists_any",
    "git_output",
    "has_any_term",
    "has_terms",
    "paths_matching",
    "plan_status",
    "profile_reason",
    "read_text",
]

CATEGORIES = (
    identity_checks,
    documentation_checks,
    build_checks,
    release_checks,
    packaging_checks,
    ci_checks,
    supply_chain_checks,
    community_checks,
)


def checks_for(repo: Path, text: str) -> dict[str, Check]:
    """The 24 checks for one repository, in C1.L1 ... C8.L3 order."""
    evidence = gather_evidence(repo, text, commands_behind_make)
    na = applicability(repo)
    checks: dict[str, Check] = {}
    for category in CATEGORIES:
        checks.update(category(evidence, na))
    return checks
