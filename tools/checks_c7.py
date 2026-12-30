# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""C7 Supply Chain: the L1, L2 and L3 checks of category 7."""

from __future__ import annotations

import re

from checks_applicability import Applicability
from checks_common import REQ, Check, Evidence, gate, paths_matching

# Decision D4: a call to a pipelines reusable workflow runs code from another
# repository, so it is pinned like any action: a full commit SHA and the
# release it names in a comment ("@<40 hex> # v0.0.6"). A repository that
# calls none has nothing to pin.
LOCKFILES = ("Cargo.lock", "uv.lock", "poetry.lock", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "go.sum", "Package.resolved")

PIPELINES_CALL = re.compile(r"""(?m)^\s*(?:-\s*)?uses:\s*['"]?sebastienrousseau/pipelines/\.github/workflows/[^@\s'"]+@(.*)$""")
PINNED_REF = re.compile(r"""^[0-9a-f]{40}['"]?\s+#\s*v\d+\.\d+\.\d+\b""")


def pipelines_pinned(workflows: str) -> bool:
    """True unless a call to a sebastienrousseau/pipelines workflow uses a ref other than a SHA with its release."""
    return all(PINNED_REF.match(ref.strip()) for ref in PIPELINES_CALL.findall(workflows))


def supply_chain_checks(ev: Evidence, na: Applicability) -> dict[str, Check]:
    dependency_scan = ev.is_file(".github/dependabot.yml") or ev.in_workflows("dependency-review", "renovate", "dependabot")
    # A website has no manifest at its root; what it locks sits in a folder.
    lockfile = bool(paths_matching(ev.repo, [*LOCKFILES, *(f"examples/{name}" for name in LOCKFILES if na.matrix)]))
    advisory = ev.in_workflows("cargo audit", "cargo deny", "pip-audit", "npm audit", "govulncheck", "osv-scanner")
    scorecard = "scorecard" in ev.workflows or "scorecard" in ev.text
    provenance = ev.anywhere("provenance", "attestation", "attest-build-provenance", "npm publish --provenance")
    return {
        "C7.L1": Check(bool(ev.is_file("SECURITY.md") and dependency_scan), "SECURITY.md + dependency scanning"),
        "C7.L2": gate(
            "lockfile + advisory audit CI + pipelines calls pinned to a SHA",
            (lockfile, na.locked),
            (advisory, na.locked or na.advisory),
            (pipelines_pinned(ev.workflows), REQ),
        ),
        "C7.L3": Check(bool(scorecard and ev.is_file("KEYS.asc") and provenance), "Scorecard + KEYS.asc + provenance"),
    }
