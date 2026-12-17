# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Fuzz targets for the text the audit reads from repositories it does not control.

`check` runs the `.compliance.yml` declaration parser and the README
template checks on arbitrary bytes and asserts what they promise. Atheris
drives it (fuzz/fuzz_atheris.py); tests/test_fuzz_corpus.py replays the
committed corpus through it in `make check`, without Atheris.
"""

from __future__ import annotations

import audit_compliance as audit

TIERS = {"L1", "L2", "L3"}
CRITICALITIES = {"incubator", "standard", "core", "unclassified"}


def check(data: bytes) -> None:
    """Raise AssertionError if a parser breaks its contract on `data`."""
    text = data.decode("utf-8", "replace")
    for relative in ("Public/Python/repo", "Private/repo", "Forks/repo"):
        tier, criticality, owner = audit.declaration_from_text(text, relative)
        assert tier in TIERS, tier
        assert criticality in CRITICALITIES, criticality
        assert "\n" not in owner and owner == owner.strip(), owner
    assert len(audit.strip_code(text)) <= len(text)
    if not audit.readme_blocking_issue(text):
        assert all(isinstance(issue, str) for issue in audit.heading_issues(text))
