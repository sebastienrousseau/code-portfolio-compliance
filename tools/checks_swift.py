# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""What a Package.swift declares: the programs it ships, whether they read
arguments, whether it has a public library, and whose packages it uses."""

from __future__ import annotations

import re
from pathlib import Path

from checks_common import git_output, read_text

TARGET = re.compile(r"\.(\w*[tT]arget)\(\s*name:\s*\"([^\"]+)\"(.*?)(?=\.\w*[tT]arget\(|\Z)", re.DOTALL)
TARGET_PATH = re.compile(r"\bpath:\s*\"([^\"]+)\"")
PACKAGE_URL = re.compile(r"\.package\([^)]*?\burl:\s*\"([^\"]+)\"")
PACKAGE_OWNER = re.compile(r"github\.com[/:]([^/\s]+)/", re.IGNORECASE)
READS_ARGUMENTS = re.compile(r"\bCommandLine\.(?:arguments|unsafeArgv|argc)\b|\bimport\s+ArgumentParser\b|\bprocessInfo\.arguments\b")
EXAMPLE_FOLDERS = {"example", "examples"}


def executable_sources(manifest: Path) -> list[Path]:
    """The source folder of every executable target, leaving out examples."""
    folders: list[Path] = []
    for kind, name, body in TARGET.findall(read_text(manifest)):
        path = TARGET_PATH.search(body)
        folder = path[1] if path else f"Sources/{name}"
        if kind == "executableTarget" and not EXAMPLE_FOLDERS & {part.lower() for part in Path(folder).parts}:
            folders.append(manifest.parent / folder)
    return folders


def reads_no_arguments(manifests: list[Path]) -> bool:
    """True when every executable's sources are found and none looks at the command line."""
    folders = [folder for manifest in manifests for folder in executable_sources(manifest)]
    sources = [sorted(folder.rglob("*.swift")) for folder in folders]
    return bool(sources) and all(sources) and not any(READS_ARGUMENTS.search(read_text(path)) for paths in sources for path in paths)


def ecosystem_is_swift(manifests: dict[str, str]) -> bool:
    """True when Package.swift is the only root manifest."""
    return [name for name, text in manifests.items() if text] == ["Package.swift"]


def swift_api_reason(manifest: str) -> str:
    return "" if ".library(" in manifest else "no public API: Package.swift declares no library product"


def dependency_reasons(repo: Path, manifest: str) -> dict[str, str]:
    """Why no lockfile or no advisory audit is asked for. The owner's own
    packages are still locked, but no advisory database covers them."""
    if ".package(" not in manifest:
        return {"locked": "no third-party dependencies to lock or audit"}
    own = PACKAGE_OWNER.search(git_output(repo, "remote", "get-url", "origin"))
    owners = [PACKAGE_OWNER.search(url) for url in PACKAGE_URL.findall(manifest)]
    if own and len(owners) == manifest.count(".package(") and all(owner and owner[1].lower() == own[1].lower() for owner in owners):
        return {"advisory": "every dependency is the owner's own package: no third-party code to audit"}
    return {}
