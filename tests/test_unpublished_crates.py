# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""A workspace crate marked `publish = false` that no release workflow
names is a development tool; anything released stays a program."""

from pathlib import Path

import compliance_checks as checks


def workspace(path: Path, manifest: str, release: str = "run: cargo publish -p demo\n") -> Path:
    (path / "Cargo.toml").write_text('[workspace]\nmembers = ["crates/demo", "conformance"]\n')
    tool = path / "conformance"
    (tool / "src").mkdir(parents=True)
    (tool / "src" / "main.rs").write_text("fn main() {}\n")
    (tool / "Cargo.toml").write_text(manifest)
    (path / ".github" / "workflows").mkdir(parents=True)
    (path / ".github" / "workflows" / "release.yml").write_text(release)
    return path


UNPUBLISHED = '[package]\nname = "demo-conformance"\npublish = false\n\n[[bin]]\nname = "conform"\npath = "src/main.rs"\n'


def test_an_unpublished_unreleased_tool_is_not_shipped(tmp_path):
    assert checks.applicability(workspace(tmp_path, UNPUBLISHED)).package.startswith("ships no program")


def test_a_published_crate_is_a_program(tmp_path):
    assert checks.applicability(workspace(tmp_path, '[package]\nname = "demo-conformance"\n')).package == ""


def test_an_unpublished_crate_that_a_release_names_is_a_program(tmp_path):
    for index, name in enumerate(("demo-conformance", "conform")):
        repo = tmp_path / str(index)
        repo.mkdir()
        assert checks.applicability(workspace(repo, UNPUBLISHED, f"run: cargo build --release --bin {name}\n")).package == ""


def test_an_unpublished_root_crate_is_a_program(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.rs").write_text("fn main() {}\n")
    (tmp_path / "Cargo.toml").write_text(UNPUBLISHED)
    assert checks.applicability(tmp_path).package == ""
