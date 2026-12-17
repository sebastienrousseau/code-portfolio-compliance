# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""C3 Build & Install UX: the L1, L2 and L3 checks of category 3."""

from __future__ import annotations

from checks_applicability import Applicability
from checks_common import REQ, Check, Evidence, gate, has_any_term


def build_checks(ev: Evidence, na: Applicability) -> dict[str, Check]:
    native_build = ev.exists("Cargo.toml", "pyproject.toml", "package.json", "go.mod", "Makefile", "CMakeLists.txt", "Package.swift")
    completions = has_any_term(ev.text, ["completion", "completions", "clap_complete"])
    manpages = has_any_term(ev.text, ["manpage", "man page", "clap_mangen", "argparse-manpage"])
    return {
        "C3.L1": Check(native_build, "native build manifest/tool"),
        "C3.L2": gate("Makefile + completion generation", (ev.exists("Makefile", "makefile"), REQ), (completions, na.cli)),
        "C3.L3": gate("GNUmakefile + manpage generation", (ev.is_file("GNUmakefile"), REQ), (manpages, na.cli)),
    }
