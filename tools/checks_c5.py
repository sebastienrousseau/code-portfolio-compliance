# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""C5 Packaging: the L1, L2 and L3 checks of category 5."""

from __future__ import annotations

from checks_applicability import Applicability
from checks_common import Check, Evidence, gate


def packaging_checks(ev: Evidence, na: Applicability) -> dict[str, Check]:
    container = ev.exists("Dockerfile", "Containerfile") or "docker build" in ev.workflows
    pkg = ev.is_dir("pkg") or ev.is_dir("packaging")
    reproducible = ev.in_workflows("reproducible", "reprotest", "diffoscope")
    return {
        "C5.L1": Check(True, "source or native registry packaging allowed"),
        "C5.L2": gate("container packaging + Repology tracking", (container, na.package), ("repology" in ev.text, na.package)),
        "C5.L3": gate("pkg/packaging generators + reproducibility CI", (pkg, na.package), (reproducible, na.package)),
    }
