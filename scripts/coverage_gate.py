#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Run pytest and hold the line coverage of tools/ at a floor.

Usage: coverage_gate.py [PYTEST_ARGS...]

Lines are recorded with sys.monitoring (Python 3.12 and later), so no
third-party coverage tool is needed. A line is executable when the compiled
module maps an instruction to it. Code run in a subprocess is not counted.
Fails when a test fails or when coverage is below FLOOR percent.
"""

from __future__ import annotations

import sys
import types
from collections import defaultdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCES = sorted((ROOT / "tools").glob("*.py"))
# The measured coverage when the gate was added, rounded down. Raise it as
# coverage rises; never lower it.
FLOOR = 94
TOOL = sys.monitoring.COVERAGE_ID


def executable_lines(path: Path) -> set[int]:
    """Every line the compiled module, or any code object inside it, maps an instruction to."""
    stack = [compile(path.read_text(encoding="utf-8"), str(path), "exec")]
    lines: set[int] = set()
    while stack:
        code = stack.pop()
        lines.update(line for _, _, line in code.co_lines() if line)  # None, or 0 for the module prologue
        stack.extend(const for const in code.co_consts if isinstance(const, types.CodeType))
    return lines


def run_pytest(args: list[str]) -> tuple[int, dict[str, set[int]]]:
    """Run pytest in this process and return its exit status and the lines hit per file."""
    hits: dict[str, set[int]] = defaultdict(set)

    def on_line(code: types.CodeType, line: int) -> object:
        hits[str(Path(code.co_filename).resolve())].add(line)
        return sys.monitoring.DISABLE

    sys.monitoring.use_tool_id(TOOL, "coverage_gate")
    sys.monitoring.register_callback(TOOL, sys.monitoring.events.LINE, on_line)
    sys.monitoring.set_events(TOOL, sys.monitoring.events.LINE)
    try:
        status = int(pytest.main(args))
    finally:
        sys.monitoring.set_events(TOOL, 0)
        sys.monitoring.free_tool_id(TOOL)
    return status, hits


def summarise(sources: list[Path], hits: dict[str, set[int]]) -> tuple[list[str], float]:
    """One row per source file and the total percentage of executable lines hit."""
    rows, covered, total = [], 0, 0
    for path in sources:
        lines = executable_lines(path)
        hit = lines & hits.get(str(path.resolve()), set())
        covered, total = covered + len(hit), total + len(lines)
        rows.append(f"{path.name}: {len(hit)}/{len(lines)} lines ({100 * len(hit) / len(lines):.1f}%)")
    return rows, 100 * covered / total if total else 100.0


def verdict(status: int, percent: float, floor: float) -> int:
    return status or (0 if percent >= floor else 1)


def main(argv: list[str]) -> int:
    status, hits = run_pytest(argv)
    rows, percent = summarise(SOURCES, hits)
    for row in rows:
        print(f"coverage: {row}")
    print(f"coverage: {percent:.1f}% of tools/ lines (floor {FLOOR}%)")
    return verdict(status, percent, FLOOR)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
