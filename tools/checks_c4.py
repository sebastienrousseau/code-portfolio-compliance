# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""C4 Releases & Binaries: the L1, L2 and L3 checks of category 4."""

from __future__ import annotations

from checks_applicability import Applicability
from checks_common import REQ, Check, Evidence, gate, git_output, has_any_term


def release_checks(ev: Evidence, na: Applicability) -> dict[str, Check]:
    tags = bool(git_output(ev.repo, "tag", "-l", timeout=4))
    changelog = ev.exists("CHANGELOG.md", "CHANGES.md", "HISTORY.md", "NEWS.md")
    release = has_any_term(ev.workflow_names + ev.workflows, ["release", "publish"])
    binaries = ev.in_workflows("upload-artifact", "upload-release-asset", "gh release", "release-action")
    static = ev.anywhere("musl", "static binary", "static binaries")
    signed = ev.anywhere("cosign", "signed tag", "git tag -s", "sigstore")
    # attest-build-provenance writes an in-toto statement with the SLSA
    # provenance predicate (slsa.dev/provenance).
    slsa = "slsa" in ev.workflows or "slsa" in ev.text or ev.in_workflows("attest-build-provenance")
    sbom = ev.anywhere("sbom", "syft", "cyclonedx", "spdx-json")
    return {
        "C4.L1": Check(bool(tags and changelog), "local tags + changelog"),
        "C4.L2": Check(bool(release and binaries), "release workflow + binary artifacts"),
        "C4.L3": gate("static binaries + signing + SLSA + SBOM", (static, na.static), (signed, REQ), (slsa, REQ), (sbom, REQ)),
    }
