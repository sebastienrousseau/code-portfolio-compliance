# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""The manual page says what `audit-compliance --help` says, both ways, and
the version is the same everywhere."""

import re
import subprocess
import sys
from pathlib import Path

import audit_compliance as audit
import pytest

import pkg

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "man" / "audit-compliance.1"
OPTION = r"(?<![\w-])--?[a-z][a-z-]*"
SECTIONS = ["NAME", "SYNOPSIS", "DESCRIPTION", "OPTIONS", "EXIT STATUS", "FILES", "EXAMPLES", "REPORTING BUGS", "SEE ALSO"]


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(ROOT / "tools" / "audit_compliance.py"), *args], capture_output=True, text=True, check=False)


def offered() -> set[str]:
    """The options that --help lists."""
    text = run("--help").stdout.split("\noptions:\n")[1]
    return set(re.findall(OPTION, " ".join(re.findall(r"^  (-.*?)(?:  |$)", text, re.MULTILINE))))


def documented() -> set[str]:
    """The options that have an entry in the page."""
    text = PAGE.read_text(encoding="utf-8").replace("\\-", "-")
    body = text.split(".SH OPTIONS\n")[1].split("\n.SH ")[0]
    entries = " ".join(re.findall(r"^\.TP\n(.*)$", body, re.MULTILINE))
    return set(re.findall(OPTION, re.sub(r"\\f[BIR]", " ", entries)))


def test_the_page_and_the_help_have_the_same_options():
    options = offered()
    assert {"-h", "--help", "--version", "--root"} <= options
    assert documented() == options


def test_the_page_has_every_section_in_order():
    found = re.findall(r"^\.SH (.+)$", PAGE.read_text(encoding="utf-8"), re.MULTILINE)
    assert [name for name in found if name in SECTIONS] == SECTIONS


def test_the_version_is_the_same_everywhere():
    assert pkg.project_version(ROOT / "pyproject.toml") == audit.__version__
    title = PAGE.read_text(encoding="utf-8").splitlines()[0].replace("\\-", "-")
    assert f'"audit-compliance {audit.__version__}"' in title


@pytest.mark.parametrize(("option", "start"), [("--version", f"audit-compliance {audit.__version__}\n"), ("--help", "usage: audit-compliance")])
def test_version_and_help_print_to_stdout_and_end_well(option, start):
    done = run(option)
    assert (done.returncode, done.stderr) == (0, "")
    assert done.stdout.startswith(start)
