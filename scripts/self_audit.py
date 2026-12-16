#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Fail unless this repository reaches the tier its .compliance.yml declares.

Usage: self_audit.py

Runs the audit on this repository alone and exits 1 when the candidate tier
is below the target, listing the signals that keep it there.
"""

from __future__ import annotations

import sys
from pathlib import Path

import audit_compliance as audit

ROOT = Path(__file__).resolve().parents[1]


def main(repo: Path = ROOT) -> int:
    result = audit.audit_repository(repo, repo.parent, {repo})
    target, candidate = str(result["target_tier"]), str(result["candidate_tier"])
    for signal in result["missing_target_signals"]:
        print(f"self-audit: missing {signal}", file=sys.stderr)
    print(f"self-audit: candidate {candidate}, target {target}")
    return 0 if int(candidate[-1]) >= int(target[-1]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
