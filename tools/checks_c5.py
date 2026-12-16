# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""C5 Packaging: the L1, L2 and L3 checks of category 5."""

from __future__ import annotations

from checks_applicability import Applicability
from checks_common import Check, Evidence, gate

# Repology tracks distro and registry packages, never container images. A
# repository whose only packaging is an image has nothing for it to track;
# a packaging directory, a package manifest with a public API or a publish
# step keeps Repology required.
CONTAINER_ONLY = "container images are not distro packages"
# "Container image (if applicable)": a command-line tool shipped through
# packaging generators (pkg/ or packaging/) needs no image; services do.
CLI_PACKAGES = "a command-line tool shipped as distribution packages; a container image applies to services"
PUBLISH_TERMS = (
    "cargo publish",
    "npm publish",
    "pnpm publish",
    "yarn npm publish",
    "twine upload",
    "pypi-publish",
    "uv publish",
    "poetry publish",
    "hatch publish",
    "flit publish",
    "gem push",
    "goreleaser",
    "nfpm",
    "cargo-deb",
    "rpmbuild",
    "homebrew",
)


def _repology_reason(ev: Evidence, container: bool, pkg: bool, na: Applicability) -> str:
    if na.package:
        return na.package
    registry_package = ev.exists("setup.py", "pyproject.toml", "Cargo.toml", "package.json", "go.mod") and not na.api
    other_packaging = pkg or registry_package or ev.exists("debian", "PKGBUILD", "flake.nix", "snap", "flatpak") or ev.in_workflows(*PUBLISH_TERMS)
    return CONTAINER_ONLY if container and not other_packaging else ""


def packaging_checks(ev: Evidence, na: Applicability) -> dict[str, Check]:
    container = ev.exists("Dockerfile", "Containerfile") or "docker build" in ev.workflows
    pkg = ev.is_dir("pkg") or ev.is_dir("packaging")
    reproducible = ev.in_workflows("reproducible", "reprotest", "diffoscope")
    repology = ("repology" in ev.text, _repology_reason(ev, container, pkg, na))
    return {
        "C5.L1": Check(True, "source or native registry packaging allowed"),
        "C5.L2": gate("container packaging + Repology tracking", (container, na.package or (CLI_PACKAGES if pkg else "")), repology),
        "C5.L3": gate("pkg/packaging generators + reproducibility CI", (pkg, na.package), (reproducible, na.package)),
    }
