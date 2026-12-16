# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Line coverage of tools/ measured with sys.monitoring, held at a floor."""

import coverage_gate as gate
import pytest

SOURCE = "def used():\n    return 1\n\n\ndef unused():\n    x = 2\n    return x\n\n\nused()\n"


def test_executable_lines_cover_every_function_body(tmp_path):
    path = tmp_path / "m.py"
    path.write_text(SOURCE)
    assert gate.executable_lines(path) == {1, 2, 5, 6, 7, 10}


def test_summary_counts_covered_lines_per_file(tmp_path):
    path = tmp_path / "m.py"
    path.write_text(SOURCE)
    rows, percent = gate.summarise([path], {str(path): {1, 2, 5, 10}})
    assert rows == [f"{path.name}: 4/6 lines (66.7%)"]
    assert percent == pytest.approx(100 * 4 / 6)


def test_a_file_never_imported_counts_as_uncovered(tmp_path):
    path = tmp_path / "m.py"
    path.write_text(SOURCE)
    assert gate.summarise([path], {})[1] == 0.0


def test_the_gate_fails_below_the_floor():
    assert gate.verdict(0, 79.9, 80) == 1
    assert gate.verdict(0, 80.0, 80) == 0
    assert gate.verdict(1, 100.0, 80) == 1  # a failing test run fails whatever the coverage
