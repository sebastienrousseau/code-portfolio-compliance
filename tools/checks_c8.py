# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""C8 Community: the L1, L2 and L3 checks of category 8."""

from __future__ import annotations

from checks_applicability import Applicability
from checks_common import Check, Evidence


def community_checks(ev: Evidence, na: Applicability) -> dict[str, Check]:
    pr_templates = (".github/pull_request_template.md", ".github/PULL_REQUEST_TEMPLATE.md", ".github/PULL_REQUEST_TEMPLATE")
    templates = (ev.repo / ".github/ISSUE_TEMPLATE").exists() and ev.exists(*pr_templates)
    devcontainer = ev.is_dir(".devcontainer") and "devcontainer" in ev.workflows
    return {
        "C8.L1": Check(bool(ev.is_file("CODE_OF_CONDUCT.md") and ev.is_file("CONTRIBUTING.md")), "Code of Conduct + contributing guide"),
        "C8.L2": Check(bool(templates and "markdownlint" in ev.workflows), "issue/PR templates + markdownlint CI"),
        "C8.L3": Check(bool(ev.is_file("AGENTS.md") and ev.is_file("CITATION.cff") and devcontainer), "AGENTS.md + CITATION.cff + devcontainer CI"),
    }
