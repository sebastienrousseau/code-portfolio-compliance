# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""API documentation with the standard library's pydoc: make api-docs, and
the audit counting a pydoc build as the API docs C6.L2 asks for."""

from pathlib import Path

import api_docs
import audit_compliance as audit

ROOT = Path(__file__).resolve().parents[1]
CI = """jobs:
  test:
    strategy:
      matrix:
        python-version: ['3.12', '3.13']
    steps:
      - run: coverage run -m pytest
      - run: python -W error -m pydoc -w demo
"""


def test_a_pydoc_build_in_ci_is_api_docs(tmp_path):
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "demo"\n')
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / ".github" / "workflows" / "ci.yml").write_text(CI)
    assert audit.checks_for(tmp_path, audit.corpus(tmp_path))["C6.L2"].ok


def test_this_repository_passes_c6_l2():
    assert audit.checks_for(ROOT, audit.corpus(ROOT))["C6.L2"].ok


def module(tmp_path: Path, name: str, source: str) -> Path:
    path = tmp_path / f"{name}.py"
    path.write_text(source)
    return path


def test_each_module_gets_an_html_page(tmp_path):
    source = module(tmp_path, "apidoc_ok", '"""A documented module."""\n\n\ndef f():\n    """Frobnicates."""\n')
    out = tmp_path / "api"
    assert api_docs.main([source], out) == 0
    assert "Frobnicates." in (out / "apidoc_ok.html").read_text()
    assert "apidoc_ok.html" in (out / "index.html").read_text()


def test_an_import_error_fails(tmp_path, capsys):
    source = module(tmp_path, "apidoc_broken", "import no_such_module_anywhere\n")
    assert api_docs.main([source], tmp_path / "api") == 1
    assert "apidoc_broken" in capsys.readouterr().err


def test_a_warning_fails(tmp_path, capsys):
    source = module(tmp_path, "apidoc_warns", 'import warnings\nwarnings.warn("old", DeprecationWarning)\n')
    assert api_docs.main([source], tmp_path / "api") == 1
    assert "old" in capsys.readouterr().err
