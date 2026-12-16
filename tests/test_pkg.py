# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""scripts/pkg.py and scripts/build_zipapp.py: the single-file command, the
package tarball and the recipes in pkg/ rendered against it."""

import base64
import hashlib
import subprocess
import sys
import tarfile
from pathlib import Path

import audit_compliance as audit
import build_zipapp
import checks_c5
import pytest

import pkg

VERSION = pkg.project_version(pkg.ROOT / "pyproject.toml")
TREE = f"{pkg.NAME}-{VERSION}"


def stage(tmp_path: Path) -> Path:
    tree = tmp_path / "stage" / TREE
    (tree / "bin").mkdir(parents=True)
    (tree / "bin" / pkg.COMMAND).write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    (tree / "bin" / pkg.COMMAND).chmod(0o700)
    licences = tree / "share" / "licenses" / pkg.NAME
    licences.mkdir(parents=True)
    (licences / "LICENSE-MIT").write_text("MIT\n", encoding="utf-8")
    (tmp_path / "sdist.tar.gz").write_bytes(b"an sdist")
    return tmp_path / "stage"


def run_main(tmp_path: Path, *extra: str) -> Path:
    out = tmp_path / "out"
    argv = ["--stage", str(stage(tmp_path)), "--out", str(out), "--sdist", str(tmp_path / "sdist.tar.gz"), *extra]
    assert pkg.main(argv) == 0
    return out


def test_the_zipapp_runs_the_audit_and_builds_reproducibly(tmp_path):
    first = build_zipapp.build(tmp_path / "a" / "audit-compliance", 86400)
    second = build_zipapp.build(tmp_path / "b" / "audit-compliance", 86400)
    assert first.read_bytes() == second.read_bytes()
    result = subprocess.run([sys.executable, "-I", str(first), "--help"], capture_output=True, text=True, check=True)
    assert "--root" in result.stdout


def test_project_version_reads_pyproject(tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\nname = "x"\nversion = "1.2.3"\n', encoding="utf-8")
    assert pkg.project_version(pyproject) == "1.2.3"
    pyproject.write_text("[project]\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="no version"):
        pkg.project_version(pyproject)


def test_the_tarball_is_reproducible_and_normalised(tmp_path):
    tree = stage(tmp_path) / TREE
    first, second = tmp_path / "a.tar.gz", tmp_path / "b.tar.gz"
    pkg.write_tarball(tree, first, 86400)
    (tree / "bin" / pkg.COMMAND).touch()
    pkg.write_tarball(tree, second, 86400)
    assert first.read_bytes() == second.read_bytes()
    with tarfile.open(first) as tar:
        members = {member.name: member for member in tar.getmembers()}
    command = members[f"{TREE}/bin/{pkg.COMMAND}"]
    assert (command.mode, command.uid, command.uname, command.mtime) == (0o755, 0, "", 86400)
    assert members[f"{TREE}/share/licenses/{pkg.NAME}/LICENSE-MIT"].mode == 0o644
    assert list(members) == sorted(members)


def test_render_fills_tokens_and_rejects_unknown_ones():
    assert pkg.render("v@VERSION@ @SHA256@", {"VERSION": "1", "SHA256": "ab"}) == "v1 ab"
    with pytest.raises(SystemExit, match="@NOPE@"):
        pkg.render("@VERSION@ @NOPE@", {"VERSION": "1"})


def test_every_recipe_is_rendered_against_the_tarball(tmp_path, monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "86400")
    out = run_main(tmp_path, "--url-base", "file:///srv")
    tarball = out / f"{TREE}-unix.tar.gz"
    digest = hashlib.sha256(tarball.read_bytes()).hexdigest()
    rendered = {path.relative_to(out).as_posix(): path.read_text(encoding="utf-8") for path in out.rglob("*") if path.is_file() and path != tarball}
    expected = {"aur/PKGBUILD", "aur/.SRCINFO", f"brew/{pkg.NAME}.rb", "nix/package.nix", f"rpm/{pkg.NAME}.spec"}
    assert expected <= set(rendered)
    for name in expected:
        assert not pkg.TOKEN.search(rendered[name]), name
    assert f"file:///srv/{tarball.name}" in rendered[f"brew/{pkg.NAME}.rb"]
    assert digest in rendered["aur/PKGBUILD"] and digest in rendered[f"brew/{pkg.NAME}.rb"]
    sdist_sri = "sha256-" + base64.b64encode(hashlib.sha256(b"an sdist").digest()).decode()
    assert sdist_sri in rendered["nix/package.nix"]


def test_the_deb_root_holds_the_tree_control_and_copyright(tmp_path):
    out = run_main(tmp_path)
    root = out / "deb" / f"{pkg.NAME}_{VERSION}-1_all"
    assert f"Version: {VERSION}-1" in (root / "DEBIAN" / "control").read_text(encoding="utf-8")
    assert (root / "usr" / "bin" / pkg.COMMAND).is_file()
    assert (root / "usr" / "share" / "doc" / pkg.NAME / "copyright").is_file()
    assert not (root / "usr" / "share" / "licenses").exists()


def test_main_needs_the_staged_tree(tmp_path):
    with pytest.raises(SystemExit, match="run make pkg"):
        pkg.main(["--stage", str(tmp_path), "--out", str(tmp_path / "out"), "--sdist", str(tmp_path / "x")])


def test_this_repository_meets_c5_l2():
    """The packages make the container image n/a, and the README links Repology."""
    check = audit.checks_for(pkg.ROOT, audit.corpus(pkg.ROOT))["C5.L2"]
    assert check.ok or check.not_applicable == checks_c5.CLI_PACKAGES
