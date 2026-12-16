# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""C7 Supply Chain: the L1, L2 and L3 checks of category 7."""

from __future__ import annotations

from checks_applicability import Applicability
from checks_common import Check, Evidence, gate


def supply_chain_checks(ev: Evidence, na: Applicability) -> dict[str, Check]:
    dependency_scan = ev.is_file(".github/dependabot.yml") or ev.in_workflows("dependency-review", "renovate", "dependabot")
    lockfile = ev.exists("Cargo.lock", "uv.lock", "poetry.lock", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "go.sum")
    advisory = ev.in_workflows("cargo audit", "cargo deny", "pip-audit", "npm audit", "govulncheck", "osv-scanner")
    scorecard = "scorecard" in ev.workflows or "scorecard" in ev.text
    provenance = ev.anywhere("provenance", "attestation", "attest-build-provenance", "npm publish --provenance")
    return {
        "C7.L1": Check(bool(ev.is_file("SECURITY.md") and dependency_scan), "SECURITY.md + dependency scanning"),
        "C7.L2": gate("lockfile + advisory audit CI", (lockfile, na.locked), (advisory, na.locked)),
        "C7.L3": Check(bool(scorecard and ev.is_file("KEYS.asc") and provenance), "Scorecard + KEYS.asc + provenance"),
    }
