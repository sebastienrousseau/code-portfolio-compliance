# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""C4.L3: static binaries, signing, SLSA provenance and an SBOM. An
interpreted program has no static binary (AGENTS.md section 6), and
actions/attest-build-provenance writes SLSA build provenance."""

from pathlib import Path

import audit_compliance as audit
import pytest

INTERPRETED = "an interpreted program has no static binary; its distro-agnostic artefact is the wheel, zipapp or package"
RELEASE = """name: Release
jobs:
  release:
    steps:
      - run: git tag -s "v1" -m "demo v1"
      - run: syft . -o spdx-json > sbom.spdx.json
{extra}"""
ATTEST = "      - uses: actions/attest-build-provenance@0000000000000000000000000000000000000000 # v3\n"


def with_release(repo: Path, extra: str = ATTEST) -> Path:
    (repo / ".github" / "workflows").mkdir(parents=True)
    (repo / ".github" / "workflows" / "release.yml").write_text(RELEASE.format(extra=extra))
    return repo


def python_cli(repo: Path) -> Path:
    (repo / "pyproject.toml").write_text('[project]\nname = "demo"\n\n[project.scripts]\ndemo = "demo.cli:main"\n')
    (repo / "demo").mkdir()
    (repo / "demo" / "cli.py").write_text("import argparse\n")
    return repo


def rust_binary(repo: Path) -> Path:
    (repo / "Cargo.toml").write_text('[package]\nname = "demo"\n')
    (repo / "src").mkdir()
    (repo / "src" / "main.rs").write_text("fn main() {}\n")
    return repo


def c4_l3(repo: Path) -> audit.Check:
    return audit.checks_for(repo, audit.corpus(repo))["C4.L3"]


@pytest.mark.parametrize("provenance", [ATTEST, "      - uses: slsa-framework/slsa-github-generator/.github/workflows/generator_generic_slsa3.yml@v2\n"])
def test_attested_build_provenance_counts_as_slsa(tmp_path, provenance):
    repo = with_release(rust_binary(tmp_path), provenance + "      - run: cargo build --target x86_64-unknown-linux-musl\n")
    assert c4_l3(repo).ok


def test_a_python_cli_has_no_static_binary_to_ship(tmp_path):
    assert c4_l3(with_release(python_cli(tmp_path))).not_applicable == INTERPRETED


def test_a_node_bin_has_no_static_binary_to_ship(tmp_path):
    (tmp_path / "package.json").write_text('{"name": "demo", "bin": {"demo": "cli.js"}}\n')
    assert c4_l3(with_release(tmp_path)).not_applicable == INTERPRETED


def test_a_rust_binary_still_needs_a_static_build(tmp_path):
    check = c4_l3(with_release(rust_binary(tmp_path)))
    assert (check.ok, check.not_applicable) == (False, "")


def test_an_interpreted_program_still_needs_signing_slsa_and_an_sbom(tmp_path):
    check = c4_l3(with_release(python_cli(tmp_path), extra=""))
    assert (check.ok, check.not_applicable) == (False, "")


def test_a_lone_main_module_is_not_a_shipped_interpreted_program(tmp_path):
    # A dev script's __main__.py (or one in a stray virtualenv) declares no
    # console script or bin: the repository may still ship compiled code.
    (tmp_path / "tools" / "gen").mkdir(parents=True)
    (tmp_path / "tools" / "gen" / "__main__.py").write_text("print('generate')\n")
    check = c4_l3(with_release(tmp_path))
    assert (check.ok, check.not_applicable) == (False, "")
