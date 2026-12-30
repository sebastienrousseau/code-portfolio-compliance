# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""The reasons a check does not apply to a repository: no program, no
package, no dependencies, no public API, no feature flags, or a profile."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from itertools import chain
from pathlib import Path

from checks_common import SKIP_DIRS, exists_any, git_output, paths_matching, read_text
from checks_site import WEBSITE, is_website
from checks_swift import dependency_reasons, ecosystem_is_swift, executable_sources, reads_no_arguments, swift_api_reason


@dataclass(frozen=True)
class Applicability:
    """Reasons a check does not apply; an empty string means it applies."""

    cli: str = ""
    package: str = ""
    locked: str = ""
    advisory: str = ""
    code: str = ""
    api: str = ""
    matrix: str = ""
    fuzz: str = ""
    powerset: str = ""
    profile: str = ""
    static: str = ""


# Programs are looked for anywhere in the tree (workspace members ship
# binaries too), outside examples, fixtures, build-only xtask crates and the
# folders whose Dockerfile only builds a development or fuzzing environment.
NOT_SHIPPED = {"testdata", "examples", "example", "fixtures", "xtask", "benches", ".devcontainer", ".clusterfuzzlite"}
GO_PRIVATE = {"internal", "cmd", "testdata", "examples", "scripts", "tools"}


def _is_go_main(path: Path) -> bool:
    return path.suffix == ".go" and not path.name.endswith("_test.go") and re.search(r"(?m)^package main\b", read_text(path, 4096)) is not None


def _is_rust_binary(path: Path) -> bool:
    if path.name == "main.rs" and path.parent.name == "src":
        return True
    return path.parent.name == "bin" and path.parent.parent.name == "src" and path.suffix == ".rs"


def _declares_program(path: Path) -> bool:
    if path.name == "Cargo.toml":
        return re.search(r"(?m)^\[\[bin\]\]", read_text(path)) is not None
    if path.name == "pyproject.toml":
        return re.search(r"(?m)^\[(project|tool\.poetry)\.scripts\]", read_text(path)) is not None
    if path.name == "package.json":
        return '"bin"' in read_text(path)
    if path.name == "Package.swift":
        return bool(executable_sources(path))
    return path.name in ("__main__.py", "Dockerfile", "Containerfile")


def is_program(path: Path) -> bool:
    return _is_go_main(path) or _is_rust_binary(path) or _declares_program(path)


def is_virtualenv(directory: Path) -> bool:
    """A Python virtualenv by name (.venv*, venv) or by the pyvenv.cfg every one holds."""
    return directory.name.startswith(".venv") or directory.name == "venv" or (directory / "pyvenv.cfg").is_file()


def source_files(repo: Path) -> list[Path]:
    """Every file under the repository, outside SKIP_DIRS and virtualenvs (whose packages ship nothing)."""
    found: list[Path] = []
    for current, dirs, files in os.walk(repo):
        dirs[:] = [name for name in dirs if name not in SKIP_DIRS and not is_virtualenv(Path(current, name))]
        found += [path for path in (Path(current, name) for name in files) if path.is_file()]
    return found


def _crate_manifest(repo: Path, path: Path) -> Path | None:
    """The Cargo.toml of the workspace crate a file belongs to; None at the root."""
    for folder in path.parents:
        if folder == repo:
            return None
        if (folder / "Cargo.toml").is_file():
            return folder / "Cargo.toml"
    return None


def is_unpublished_tool(repo: Path, path: Path, releases: str) -> bool:
    """A workspace crate with `publish = false` whose names no release workflow mentions: run here, shipped nowhere."""
    manifest = _crate_manifest(repo, path) if path.suffix == ".rs" or path.name == "Cargo.toml" else None
    text = read_text(manifest) if manifest else ""
    if not re.search(r"(?m)^publish\s*=\s*false\b", text):
        return False
    names = re.findall(r'(?m)^name\s*=\s*"([^"]+)"', text)
    return not any(re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", releases) for name in names)


def shipped_programs(repo: Path, files: list[Path]) -> list[Path]:
    workflows = paths_matching(repo, [".github/workflows/*.yml", ".github/workflows/*.yaml"])
    releases = "\n".join(read_text(path) for path in workflows if re.search("release|publish", path.name))
    found = [path for path in files if not NOT_SHIPPED & set(path.relative_to(repo).parts) and is_program(path)]
    return [path for path in found if not is_unpublished_tool(repo, path, releases)]


# An argument-less entry point (a stdio language server) has no options to
# complete and no parser to generate a manpage from. Only a Python console
# script resolved to a package in the repository qualifies; any other
# program, or a script table entry this cannot read, keeps the checks.
SCRIPTS_TABLE = re.compile(r"(?ms)^\[(?:project|tool\.poetry)\.scripts\]\s*$(.*?)(?=^\[|\Z)")
SCRIPT_ENTRY = re.compile(r"""^[\w.-]+\s*=\s*["']([A-Za-z_]\w*)[\w.]*(?::[\w.]+)?["']\s*(?:#.*)?$""")
ARGUMENT_PARSER = re.compile(
    r"(?m)^\s*(?:from|import)\s+(?:argparse|optparse|getopt|click|rich_click|cloup|asyncclick|typer|docopt|fire|cyclopts|plac|jsonargparse)\b|\bargv\b"
)


def _script_packages(pyproject: Path) -> list[str] | None:
    """Top-level packages of every console script, or None when an entry is not a plain "module:function" string."""
    packages: list[str] = []
    for table in SCRIPTS_TABLE.findall(read_text(pyproject)):
        for line in filter(None, (line.strip() for line in table.splitlines())):
            match = SCRIPT_ENTRY.match(line)
            if not match and not line.startswith("#"):
                return None
            packages += [match[1]] if match else []
    return packages or None


def _package_sources(root: Path, package: str) -> list[Path] | None:
    for base in (root, root / "src") if package else ():
        if (base / package).is_dir():
            return sorted(path for path in (base / package).rglob("*.py") if not SKIP_DIRS.intersection(path.parts))
        if (base / f"{package}.py").is_file():
            return [base / f"{package}.py"]
    return None


def _entry_point_sources(programs: list[Path]) -> list[Path] | None:
    """The sources of every console script's package, or None when any script cannot be resolved to one."""
    pyprojects = [path for path in programs if path.name == "pyproject.toml"]
    found = [_package_sources(path.parent, package) for path in pyprojects for package in _script_packages(path) or [""]]
    return list(chain.from_iterable(found)) if found and all(found) else None


def _python_reads_no_arguments(programs: list[Path], others: list[Path]) -> bool:
    sources = _entry_point_sources(programs) or []
    if not sources or any(path not in sources for path in others):
        return False
    return not any(ARGUMENT_PARSER.search(read_text(path)) for path in sources)


def argumentless_entry_points(programs: list[Path]) -> bool:
    """True when every program is a Python console script or a Swift executable (or a container running one) that parses no arguments."""
    others = [path for path in programs if path.name != "pyproject.toml" and path.name not in ("Dockerfile", "Containerfile")]
    if others and all(path.name == "Package.swift" for path in others):
        return reads_no_arguments(others)
    return _python_reads_no_arguments(programs, others)


# A package.json that only pins dev tooling (a static site's linters) is
# private and declares no entry point: nothing is published, so it has no
# API and no program. Any entry or workspace key keeps the checks.
NODE_ENTRY_KEYS = ("bin", "main", "exports", "module", "browser", "types", "typings", "workspaces")
TOOLING_ONLY = "a private package.json with no bin, main or exports: dev tooling only, nothing published"


def is_tooling_package(package_json: str) -> bool:
    try:
        manifest = json.loads(package_json) if package_json else None
    except ValueError:
        return False
    return isinstance(manifest, dict) and manifest.get("private") is True and not any(key in manifest for key in NODE_ENTRY_KEYS)


def has_public_go(repo: Path, files: list[Path]) -> bool:
    return any(not (GO_PRIVATE & set(path.relative_to(repo).parts)) and not path.name.endswith("_test.go") for path in files if path.suffix == ".go")


def _program_reasons(program_free: bool, tooling_only: bool) -> dict[str, str]:
    if not program_free:
        return {}
    if tooling_only:
        return {
            "cli": f"{TOOLING_ONLY}: no command line to complete or document as a manpage",
            "package": f"{TOOLING_ONLY}: no program to package",
            "static": f"{TOOLING_ONLY}: no program to link",
        }
    return {
        "cli": "no command-line entry point (library or action): nothing to complete or document as a manpage",
        "package": "ships no program a distribution or a container would package (library or action)",
        "static": "ships no program to link statically (library or action)",
    }


def _cli_reasons(repo: Path, files: list[Path], has_manifest: bool, is_action: bool, tooling_only: bool) -> dict[str, str]:
    programs = shipped_programs(repo, files)
    # Conservative: a repository is program-free only when a manifest says it
    # is a library, or it is an action. Anything unrecognised stays applicable.
    reasons = _program_reasons(not programs and (has_manifest or is_action), tooling_only)
    if programs and argumentless_entry_points(programs):
        reasons["cli"] = "no entry point parses arguments (no argument parser in its package): no options to complete or generate a manpage from"
    if interpreted_only(programs):
        reasons["static"] = INTERPRETED
    return reasons


# A static binary is a compiled-language artefact (AGENTS.md section 6: no
# Rust or Unix convention where the language has its own). Programs that are
# all Python console scripts, __main__ modules or Node bins (a container
# running one aside) ship a wheel, zipapp or package instead.
INTERPRETED = "an interpreted program has no static binary; its distro-agnostic artefact is the wheel, zipapp or package"
# At least one must be declared in a manifest (a console script or a bin);
# a lone __main__.py is too often a dev script to stand for the product.
DECLARED_INTERPRETED = {"pyproject.toml", "package.json"}
INTERPRETED_PROGRAMS = {*DECLARED_INTERPRETED, "__main__.py"}
CONTAINER_FILES = {"Dockerfile", "Containerfile"}


def interpreted_only(programs: list[Path]) -> bool:
    names = {path.name for path in programs}
    return bool(names & DECLARED_INTERPRETED) and names <= INTERPRETED_PROGRAMS | CONTAINER_FILES


# uv's own switch for a project that is not a package: no build, no API.
NOT_A_PACKAGE = re.compile(r"(?ms)^\[tool\.uv\]\s*$(?:(?!^\[).)*?^package\s*=\s*false\s*$")


def _api_reason(repo: Path, files: list[Path], manifests: dict[str, str], na_code: str) -> str:
    go_mod = manifests["go.mod"]
    public_go = bool(go_mod) and has_public_go(repo, files)
    node_api = bool(manifests["package.json"]) and not is_tooling_package(manifests["package.json"])
    if public_go or manifests["Cargo.toml"] or node_api:
        return ""
    if manifests["pyproject.toml"]:
        if NOT_A_PACKAGE.search(manifests["pyproject.toml"]):
            return "not a package: pyproject.toml sets [tool.uv] package = false, so there is no public API"
        return ""
    if manifests["package.json"]:
        return f"{TOOLING_ONLY}, so there is no public API"
    return "no public API: only commands and internal packages" if go_mod else na_code


# A GitHub profile repository is <account>/<account>. An organisation's main
# repository can be named the same way (agentgateway/agentgateway) and is no
# profile, which the remote alone cannot tell apart offline, so the owner
# declared in .compliance.yml must be that account too.
GITHUB_REMOTE = re.compile(r"github\.com[/:]([^/\s]+)/([^/\s]+?)(?:\.git)?/?$", re.IGNORECASE)
DECLARED_OWNER = re.compile(r"(?m)^\s*owner\s*:\s*['\"]?([^#'\"\s]+)")


def profile_reason(repo: Path) -> str:
    """Why README checks do not apply: a GitHub profile repository's README.md is the rendered profile."""
    match = GITHUB_REMOTE.search(git_output(repo, "remote", "get-url", "origin"))
    owner = DECLARED_OWNER.search(read_text(repo / ".compliance.yml", 32_000))
    if match and owner and match[1].lower() == match[2].lower() == owner[1].lower():
        return "a GitHub profile repository: README.md is the rendered profile, not a project README"
    return ""


NO_FEATURES = "feature powersets are a Cargo concept; this ecosystem has no feature flags (AGENTS.md §6)"


def _dependency_reasons(repo: Path, manifests: dict[str, str], is_action: bool) -> dict[str, str]:
    if ecosystem_is_swift(manifests):
        return dependency_reasons(repo, manifests["Package.swift"])
    return {"locked": _dependency_reason(manifests, is_action)}


def _dependency_reason(manifests: dict[str, str], is_action: bool) -> str:
    go_mod = manifests["go.mod"]
    other_manifest = bool(manifests["Cargo.toml"] or manifests["pyproject.toml"] or manifests["package.json"])
    has_manifest = bool(go_mod) or other_manifest
    go_requires_nothing = bool(go_mod) and re.search(r"(?m)^require\b", go_mod) is None
    if (not has_manifest and is_action) or (go_requires_nothing and not other_manifest):
        return "no third-party dependencies to lock or audit"
    return ""


def _code_reason(has_manifest: bool, is_action: bool) -> str:
    if is_action and not has_manifest:
        return "a composite action with no language manifest: no API, coverage or toolchain matrix to run"
    return ""


def _website_reasons() -> dict[str, str]:
    """The owner's decision of 2026-12-30: what an installed program needs does
    not apply to a website. Links, scripts, tests with coverage, the security
    policy, signing keys and Scorecard still do."""
    return {name: WEBSITE for name in ("cli", "package", "static", "api", "matrix", "fuzz")}


def applicability(repo: Path) -> Applicability:
    manifests = {name: read_text(repo / name) for name in ("go.mod", "Cargo.toml", "pyproject.toml", "package.json", "Package.swift")}
    has_manifest = any(manifests.values())
    is_action = exists_any(repo, ["action.yml", "action.yaml"])
    files = source_files(repo)
    if is_website(repo, manifests) and not shipped_programs(repo, files):
        return Applicability(**_website_reasons(), powerset=NO_FEATURES, profile=profile_reason(repo))
    tooling_only = is_tooling_package(manifests["package.json"]) and not any(manifests[name] for name in manifests if name != "package.json")
    na_code = _code_reason(has_manifest, is_action)
    return Applicability(
        **_cli_reasons(repo, files, has_manifest, is_action, tooling_only),
        **_dependency_reasons(repo, manifests, is_action),
        code=na_code,
        api=swift_api_reason(manifests["Package.swift"]) if ecosystem_is_swift(manifests) else _api_reason(repo, files, manifests, na_code),
        profile=profile_reason(repo),
        powerset="" if manifests["Cargo.toml"] else NO_FEATURES,
    )
