# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""make self-audit: this repository reaches the tier its .compliance.yml declares."""

import self_audit


def test_below_the_declared_tier_fails(tmp_path, capsys):
    (tmp_path / ".compliance.yml").write_text("tier: L2\n")
    assert self_audit.main(tmp_path) == 1
    out = capsys.readouterr()
    assert "candidate L0, target L2" in out.out
    assert "C1.L1 (" in out.err


def test_at_the_declared_tier_passes(monkeypatch, tmp_path, capsys):
    (tmp_path / ".compliance.yml").write_text("tier: L1\n")
    monkeypatch.setattr(self_audit.audit, "audit_repository", lambda *_: {"target_tier": "L1", "candidate_tier": "L2", "missing_target_signals": []})
    assert self_audit.main(tmp_path) == 0
    assert "candidate L2, target L1" in capsys.readouterr().out
