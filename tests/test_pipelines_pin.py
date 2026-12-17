# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""C7.L2 and decision D4: a call to a sebastienrousseau/pipelines reusable
workflow is pinned to a full commit SHA with its release in a comment."""

from pathlib import Path

import audit_compliance as audit
import pytest

SHA = "0123456789abcdef0123456789abcdef01234567"
CALL = "jobs:\n  ci:\n    uses: sebastienrousseau/pipelines/.github/workflows/rust-ci.yml@{ref}\n"
AUDITED = "jobs:\n  audit:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: cargo audit\n"


def repo_with(path: Path, *calls: str, locked: bool = True) -> Path:
    workflows = path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    if locked:
        (path / "Cargo.toml").write_text('[package]\nname = "demo"\n\n[dependencies]\nserde = "1"\n')
        (path / "Cargo.lock").write_text("version = 4\n")
        (workflows / "audit.yml").write_text(AUDITED)
    else:
        (path / "go.mod").write_text("module example.com/demo\n\ngo 1.25\n")  # requires nothing: C7.L2 is n/a
    for index, ref in enumerate(calls):
        (workflows / f"call{index}.yml").write_text(CALL.format(ref=ref))
    return path


def c7_l2(repo: Path) -> audit.Check:
    return audit.checks_for(repo, audit.corpus(repo))["C7.L2"]


@pytest.mark.parametrize("ref", ["main", "v0.0.6", SHA, f"{SHA} # main", f"{SHA[:12]} # v0.0.6"])
def test_a_pipelines_call_not_pinned_to_a_sha_and_release_fails(tmp_path, ref):
    check = c7_l2(repo_with(tmp_path, ref))
    assert not check.ok
    assert check.not_applicable == ""


def test_one_unpinned_call_among_pinned_ones_fails(tmp_path):
    assert not c7_l2(repo_with(tmp_path, f"{SHA} # v0.0.6", "main")).ok


def test_pipelines_calls_pinned_to_a_sha_and_release_pass(tmp_path):
    assert c7_l2(repo_with(tmp_path, f"{SHA} # v0.0.6", f"{SHA}  # v0.0.12")).ok


def test_a_repository_that_calls_no_pipelines_workflow_is_unaffected(tmp_path):
    assert c7_l2(repo_with(tmp_path)).ok


def test_an_unpinned_call_fails_even_without_dependencies(tmp_path):
    # Nothing to lock is no reason to run a workflow from a moving ref.
    check = c7_l2(repo_with(tmp_path, "main", locked=False))
    assert not check.ok
    assert check.not_applicable == ""


def test_a_pinned_call_keeps_a_dependency_free_repository_not_applicable(tmp_path):
    assert c7_l2(repo_with(tmp_path, f"{SHA} # v0.0.6", locked=False)).not_applicable
