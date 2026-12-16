# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""A virtualenv's packages are not the repository's programs, whatever the
folder is called: .venv*, venv, or any directory holding pyvenv.cfg."""

from pathlib import Path

import compliance_checks as checks
import pytest

LIBRARY = "no command-line entry point (library or action): nothing to complete or document as a manpage"


def library_with_env(repo: Path, folder: str, marker: bool) -> Path:
    (repo / "pyproject.toml").write_text('[project]\nname = "demo"\n')
    site = repo / folder / "lib" / "python3.13" / "site-packages" / "pip"
    site.mkdir(parents=True)
    (site / "__main__.py").write_text("import sys\nsys.exit(main())\n")
    if marker:
        (repo / folder / "pyvenv.cfg").write_text("home = /usr/bin\n")
    return repo


@pytest.mark.parametrize(("folder", "marker"), [(".venv", False), (".venv-docs", False), ("venv", False), ("env", True), ("tools-env", True)])
def test_a_virtualenv_ships_no_program(tmp_path, folder, marker):
    assert checks.applicability(library_with_env(tmp_path, folder, marker)).cli == LIBRARY


def test_a_folder_named_env_without_pyvenv_cfg_is_still_searched(tmp_path):
    # Only the marker makes an arbitrary name a virtualenv.
    assert checks.applicability(library_with_env(tmp_path, "env", False)).cli == ""
