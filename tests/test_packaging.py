# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""C5.L2: Repology tracks distro packages, so a repository whose only
packaging is a container image has nothing for Repology to track."""

from pathlib import Path

import audit_compliance as audit
import pytest

PUBLISH_IMAGE = """name: Image
on: {push: {tags: ['v*']}}
jobs:
  image:
    runs-on: ubuntu-24.04
    steps:
      - run: docker build -t ghcr.io/example/demo:latest . && docker push ghcr.io/example/demo:latest
"""


def container_only(path: Path) -> Path:
    """Only a Containerfile and a workflow that builds and pushes the image."""
    (path / "Containerfile").write_text('FROM alpine:3.22\nENTRYPOINT ["demo"]\n')
    (path / ".github" / "workflows").mkdir(parents=True)
    (path / ".github" / "workflows" / "image.yml").write_text(PUBLISH_IMAGE)
    return path


def c5_l2(repo: Path) -> audit.Check:
    return audit.checks_for(repo, audit.corpus(repo))["C5.L2"]


def test_a_container_only_repository_has_no_distro_package_to_track(tmp_path):
    check = c5_l2(container_only(tmp_path))
    assert check.not_applicable == "container images are not distro packages"


@pytest.mark.parametrize(
    "other_packaging",
    [
        lambda repo: (repo / "pkg").mkdir(),
        lambda repo: (repo / "packaging").mkdir(),
        lambda repo: (repo / ".github" / "workflows" / "release.yml").write_text("steps:\n  - run: cargo publish\n"),
        lambda repo: (repo / ".github" / "workflows" / "release.yml").write_text("steps:\n  - uses: pypa/gh-action-pypi-publish@v1\n"),
        lambda repo: (repo / "pyproject.toml").write_text('[project]\nname = "demo"\n'),  # a package a registry may carry
        lambda repo: (repo / "setup.py").write_text("from setuptools import setup\nsetup()\n"),
    ],
)
def test_a_container_beside_other_packaging_still_needs_repology(tmp_path, other_packaging):
    repo = container_only(tmp_path)
    other_packaging(repo)
    check = c5_l2(repo)
    assert not check.ok
    assert check.not_applicable == ""


def test_a_container_with_repology_tracking_passes(tmp_path):
    repo = container_only(tmp_path)
    (repo / "pkg").mkdir()
    (repo / "README.md").write_text("[![Packaging status](https://repology.org/badge/vertical-allrepos/demo.svg)](https://repology.org/project/demo)\n")
    assert c5_l2(repo).ok


def test_a_container_beside_a_project_that_is_not_a_package_has_nothing_to_track(tmp_path):
    repo = container_only(tmp_path)
    (repo / "pyproject.toml").write_text('[project]\nname = "demo"\n\n[tool.uv]\npackage = false\n')
    assert c5_l2(repo).not_applicable == "container images are not distro packages"


CLI_PACKAGES = "a command-line tool shipped as distribution packages; a container image applies to services"


def cli_with_packaging(path: Path) -> Path:
    (path / "pyproject.toml").write_text('[project]\nname = "demo"\n\n[project.scripts]\ndemo = "demo.cli:main"\n')
    (path / "pkg" / "deb").mkdir(parents=True)
    return path


def test_a_cli_shipped_by_packaging_generators_needs_no_container(tmp_path):
    repo = cli_with_packaging(tmp_path)
    (repo / "README.md").write_text("[![Packaging status](https://repology.org/badge/vertical-allrepos/demo.svg)](https://repology.org/project/demo)\n")
    check = c5_l2(repo)
    assert check.not_applicable == CLI_PACKAGES


def test_a_cli_shipped_by_packaging_generators_still_needs_repology(tmp_path):
    check = c5_l2(cli_with_packaging(tmp_path))
    assert (check.ok, check.not_applicable) == (False, "")


def test_a_cli_without_packaging_generators_still_needs_a_container(tmp_path):
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "demo"\n\n[project.scripts]\ndemo = "demo.cli:main"\n')
    (tmp_path / "README.md").write_text("https://repology.org/project/demo\n")
    check = c5_l2(tmp_path)
    assert (check.ok, check.not_applicable) == (False, "")
