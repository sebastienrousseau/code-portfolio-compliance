# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""C1 Identity & README: the L1, L2 and L3 checks of category 1."""

from __future__ import annotations

import re

from checks_applicability import Applicability
from checks_common import Check, Evidence, has_any_term


def _profile_identity(ev: Evidence, na: Applicability) -> dict[str, Check]:
    """C1 for a GitHub profile: the licence and the security policy still apply; project README sections do not."""
    license_present = ev.exists("LICENSE", "LICENSE.md", "LICENSE.txt", "LICENSE-APACHE", "LICENSE-MIT", "COPYING")
    return {
        "C1.L1": Check(bool(ev.readme and license_present), "README + license (the README is the profile)"),
        "C1.L2": Check(bool("readme" in ev.workflows and ev.is_file("SECURITY.md")), "README CI + SECURITY.md"),
        "C1.L3": Check(False, "install-snippet CI + toolchain policy matrix", na.profile),
    }


def identity_checks(ev: Evidence, na: Applicability) -> dict[str, Check]:
    if na.profile:
        return _profile_identity(ev, na)
    readme = ev.readme
    license_present = ev.exists("LICENSE", "LICENSE.md", "LICENSE.txt", "LICENSE-APACHE", "LICENSE-MIT", "COPYING")
    sections = "quick start" in readme.lower() and "development" in readme.lower()
    stability = re.search(r"(?im)^## stability guarantees\s*$", readme) is not None
    security_section = re.search(r"(?im)^## security\s*$", readme) is not None
    toolchain_matrix = has_any_term(readme, ["msrv by", "minimum toolchain", "toolchain policy"]) and "|" in readme
    return {
        "C1.L1": Check(bool(readme and license_present and sections), "README + Quick Start + Development + license"),
        "C1.L2": Check(bool("readme" in ev.workflows and stability and security_section), "README CI + Stability guarantees + Security"),
        "C1.L3": Check(bool(ev.in_workflows("readme", "install snippet", "doctest") and toolchain_matrix), "install-snippet CI + toolchain policy matrix"),
    }
