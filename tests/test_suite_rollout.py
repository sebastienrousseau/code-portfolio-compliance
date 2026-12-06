# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Tests for tools/suite_rollout.py: stamp, check and apply."""

from __future__ import annotations

import importlib.util
import re
import shutil
from pathlib import Path

import pytest
import suite_rollout as sc

STAMP = re.compile(r'^CANONICAL_SHA256 = "([^"]*)"', re.MULTILINE)
SAMPLE = 'x = 1\nCANONICAL_SHA256 = "PLACEHOLDER"  # fmt: skip # noqa: E501\ny = 2\n'


def stamp_of(text: str) -> str:
    return STAMP.search(text).group(1)


def run_self_check(path: Path) -> None:
    """Run a conformance file's own `test_this_file_is_the_canonical_copy`."""
    spec = importlib.util.spec_from_file_location(f"conformance_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.test_this_file_is_the_canonical_copy()


def make_canonical(tmp_path: Path) -> Path:
    canonical = tmp_path / "canonical"
    canonical.mkdir()
    for name in sc.NAMES:
        (canonical / name).write_text(sc.stamp_text(f"# {name}\n" + SAMPLE), encoding="utf-8")
    return canonical


def make_repo(root: Path, rel: str, canonical: Path, names: tuple[str, ...] = sc.NAMES) -> Path:
    repo = root / rel
    (repo / "tests").mkdir(parents=True)
    for name in names:
        shutil.copyfile(canonical / name, repo / "tests" / name)
    return repo


# --- stamp -----------------------------------------------------------------


def test_stamp_writes_the_digest_of_the_blanked_text():
    stamped = sc.stamp_text(SAMPLE)
    assert stamp_of(stamped) == sc.digest(stamped) == sc.digest(SAMPLE)
    assert stamped.endswith('"  # fmt: skip # noqa: E501\ny = 2\n')


def test_stamp_is_a_fixed_point():
    stamped = sc.stamp_text(SAMPLE)
    assert sc.stamp_text(stamped) == stamped


def test_any_edit_changes_the_stamp():
    edited = SAMPLE.replace("y = 2", "y = 3")
    assert stamp_of(sc.stamp_text(edited)) != stamp_of(sc.stamp_text(SAMPLE))


@pytest.mark.parametrize("text", ["x = 1\n", SAMPLE + SAMPLE])
def test_stamp_needs_exactly_one_stamp_line(text):
    with pytest.raises(ValueError, match="exactly one"):
        sc.stamp_text(text)


def test_a_restamped_edit_passes_the_files_own_self_check(tmp_path):
    """The stamp is the one the vendored self-check computes, not a lookalike."""
    # Separate directories: a same-size rewrite within one second would
    # otherwise be imported from the stale bytecode of the first.
    (tmp_path / "edited").mkdir()
    (tmp_path / "restamped").mkdir()
    for name in sc.NAMES:
        source = (sc.CANONICAL_DIR / name).read_text(encoding="utf-8")
        edited = source.replace('"""Vendored', '"""Edited and vendored', 1)
        assert edited != source
        (tmp_path / "edited" / name).write_text(edited, encoding="utf-8")
        with pytest.raises(AssertionError):
            run_self_check(tmp_path / "edited" / name)
        (tmp_path / "restamped" / name).write_text(sc.stamp_text(edited), encoding="utf-8")
        run_self_check(tmp_path / "restamped" / name)


def test_stamp_rewrites_only_files_that_need_it(tmp_path):
    canonical = make_canonical(tmp_path)
    first = canonical / sc.NAMES[0]
    first.write_text(first.read_text(encoding="utf-8").replace("y = 2", "y = 4"), encoding="utf-8")
    assert sc.stamp(canonical) == [sc.NAMES[0]]
    assert stamp_of(first.read_text(encoding="utf-8")) == sc.digest(first.read_text(encoding="utf-8"))
    assert sc.stamp(canonical) == []


@pytest.mark.parametrize("name", sc.NAMES)
def test_the_committed_canonical_files_carry_a_correct_stamp(name):
    """A hand-edit without `stamp` fails here, before it is rolled out."""
    path = sc.CANONICAL_DIR / name
    text = path.read_text(encoding="utf-8")
    assert stamp_of(text) == sc.digest(text), f"{path} is not stamped; run `python3 tools/suite_rollout.py stamp`"
    run_self_check(path)


# --- check -----------------------------------------------------------------


def test_check_reports_identical_drifted_and_missing_copies(tmp_path):
    canonical = make_canonical(tmp_path)
    root = tmp_path / "Code"
    same = make_repo(root, "Python/same", canonical)
    drifted = make_repo(root, "Python/drifted", canonical)
    (drifted / "tests" / sc.NAMES[1]).write_text("edited\n", encoding="utf-8")
    missing = make_repo(root, "Python/missing", canonical, names=sc.NAMES[:1])
    make_repo(root, "Python/unrelated", canonical, names=())
    assert sc.check(root, canonical) == {
        drifted: {sc.NAMES[0]: "identical", sc.NAMES[1]: "drifted"},
        missing: {sc.NAMES[0]: "identical", sc.NAMES[1]: "missing"},
        same: {sc.NAMES[0]: "identical", sc.NAMES[1]: "identical"},
    }


def test_check_finds_repositories_at_every_supported_depth(tmp_path):
    canonical = make_canonical(tmp_path)
    root = tmp_path / "Code"
    found = [make_repo(root, rel, canonical) for rel in ("", "a", "a/b", "a/b/c")]
    make_repo(root, "a/b/c/d", canonical)
    assert sorted(sc.check(root, canonical)) == sorted(found)


def test_check_skips_hidden_directories(tmp_path):
    """Worktrees under .worktrees/ and virtualenvs are copies, not repositories."""
    canonical = make_canonical(tmp_path)
    root = tmp_path / "Code"
    repo = make_repo(root, "Python/repo", canonical)
    make_repo(root, "Python/.worktrees/repo-topic", canonical)
    make_repo(root, ".hidden/repo", canonical)
    assert list(sc.check(root, canonical)) == [repo]


def test_check_command_exits_non_zero_on_drift(tmp_path, monkeypatch, capsys):
    canonical = make_canonical(tmp_path)
    monkeypatch.setattr(sc, "CANONICAL_DIR", canonical)
    root = tmp_path / "Code"
    make_repo(root, "Python/same", canonical)
    assert sc.main(["check", str(root)]) == 0
    make_repo(root, "Python/missing", canonical, names=sc.NAMES[1:])
    assert sc.main(["check", str(root)]) == 1
    out = capsys.readouterr().out
    assert f"Python/missing  {sc.NAMES[0]}: missing  {sc.NAMES[1]}: identical" in out
    assert out.rstrip().endswith("2 repositories, 1 with drift")


def test_check_command_fails_when_nothing_vendors_the_files(tmp_path, capsys):
    assert sc.main(["check", str(tmp_path)]) == 1
    assert "no repository" in capsys.readouterr().out


# --- apply -----------------------------------------------------------------


def test_apply_copies_both_files_into_tests(tmp_path, monkeypatch):
    canonical = make_canonical(tmp_path)
    monkeypatch.setattr(sc, "CANONICAL_DIR", canonical)
    repo = make_repo(tmp_path, "repo", canonical, names=())
    (repo / "tests" / sc.NAMES[0]).write_text("old\n", encoding="utf-8")
    assert sc.main(["apply", str(repo)]) == 0
    assert sc.check(tmp_path, canonical)[repo] == dict.fromkeys(sc.NAMES, "identical")


def test_apply_refuses_a_directory_without_tests(tmp_path):
    with pytest.raises(SystemExit, match="no tests/ directory"):
        sc.main(["apply", str(tmp_path)])
    assert not (tmp_path / "tests").exists()


def test_stamp_command_stamps_the_canonical_files(tmp_path, monkeypatch, capsys):
    canonical = make_canonical(tmp_path)
    monkeypatch.setattr(sc, "CANONICAL_DIR", canonical)
    assert sc.main(["stamp"]) == 0
    assert "already stamped" in capsys.readouterr().out
