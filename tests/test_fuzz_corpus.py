# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Replay the fuzzing corpus through the fuzz targets, without Atheris."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

FUZZ = Path(__file__).resolve().parents[1] / "fuzz"
sys.path.insert(0, str(FUZZ))

import targets

CORPUS = sorted((FUZZ / "corpus").iterdir())


def test_corpus_is_not_empty() -> None:
    assert len(CORPUS) >= 8


@pytest.mark.parametrize("seed", CORPUS, ids=lambda path: path.name)
def test_corpus_input_keeps_the_contract(seed: Path) -> None:
    targets.check(seed.read_bytes())


def test_check_catches_a_broken_contract(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(targets.audit, "declaration_from_text", lambda text, relative: ("L9", "core", ""))
    with pytest.raises(AssertionError):
        targets.check(b"tier: L9")
