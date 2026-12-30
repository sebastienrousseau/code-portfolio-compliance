# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Swift packages: what counts as a program, an API, a lockfile, API docs
and an API-breakage check when the manifest is Package.swift."""

import subprocess
from pathlib import Path

import audit_compliance as audit
import compliance_checks as checks

LIBRARY = """
let package = Package(
  name: "Demo",
  products: [.library(name: "Demo", targets: ["Demo"])],
  dependencies: [%s],
  targets: [.target(name: "Demo"), .testTarget(name: "DemoTests", dependencies: ["Demo"])]
)
"""
PROGRAM = """
let package = Package(
  name: "Demo",
  products: [.executable(name: "demo", targets: ["Demo"])],
  targets: [.executableTarget(name: "Demo"%s), .testTarget(name: "DemoTests", path: "Tests")]
)
"""
OWN = '.package(url: "https://github.com/owner/Core.git", from: "0.0.4")'
OTHER = '.package(url: "https://github.com/apple/swift-nio.git", from: "2.0.0")'


def package(path: Path, manifest: str, main: str = "", source: str = "Sources/Demo") -> Path:
    (path / "Package.swift").write_text(manifest)
    if main:
        (path / source).mkdir(parents=True)
        (path / source / "main.swift").write_text(main)
    for args in (["init", "-q"], ["remote", "add", "origin", "https://github.com/owner/Demo.git"]):
        subprocess.run(["git", "-C", str(path), *args], check=True)
    return path


def workflow(path: Path, text: str) -> None:
    (path / ".github" / "workflows").mkdir(parents=True)
    (path / ".github" / "workflows" / "ci.yml").write_text(text)


def run(repo: Path) -> dict[str, checks.Check]:
    return audit.checks_for(repo, audit.corpus(repo))


def test_a_library_ships_no_program(tmp_path):
    na = checks.applicability(package(tmp_path, LIBRARY % ""))
    assert na.cli.startswith("no command-line entry point")
    assert na.package.startswith("ships no program")
    assert na.static.startswith("ships no program")
    assert na.api == ""


def test_build_only_dockerfiles_are_not_programs(tmp_path):
    repo = package(tmp_path, LIBRARY % "")
    for folder in (".devcontainer", ".clusterfuzzlite"):
        (repo / folder).mkdir()
        (repo / folder / "Dockerfile").write_text("FROM swift:6.2\n")
    assert checks.applicability(repo).package.startswith("ships no program")


def test_a_root_dockerfile_is_still_a_program(tmp_path):
    repo = package(tmp_path, LIBRARY % "")
    (repo / "Dockerfile").write_text("FROM swift:6.2\n")
    assert checks.applicability(repo).package == ""


def test_an_executable_target_is_a_program_without_a_public_api(tmp_path):
    na = checks.applicability(package(tmp_path, PROGRAM % "", "print(1)\n"))
    assert na.package == ""
    assert na.static == ""
    assert na.api.startswith("no public API")


def test_a_program_that_reads_no_arguments_has_nothing_to_complete(tmp_path):
    na = checks.applicability(package(tmp_path, PROGRAM % "", "print(1)\n"))
    assert na.cli.startswith("no entry point parses arguments")


def test_a_program_that_reads_arguments_keeps_the_checks(tmp_path):
    for index, main in enumerate(("print(CommandLine.arguments[1])\n", "import ArgumentParser\n", "let a = ProcessInfo.processInfo.arguments\n")):
        repo = tmp_path / str(index)
        repo.mkdir()
        assert checks.applicability(package(repo, PROGRAM % "", main)).cli == ""


def test_a_program_whose_sources_are_missing_keeps_the_checks(tmp_path):
    assert checks.applicability(package(tmp_path, PROGRAM % "")).cli == ""


def test_an_example_target_is_not_shipped(tmp_path):
    source = "Examples/Demo"
    repo = package(tmp_path, PROGRAM % f', path: "{source}"', "print(1)\n", source)
    assert checks.applicability(repo).package.startswith("ships no program")


def test_no_dependencies_means_nothing_to_lock(tmp_path):
    assert run(package(tmp_path, LIBRARY % ""))["C7.L2"].not_applicable.startswith("no third-party dependencies")


def test_the_owners_own_packages_still_need_a_lockfile(tmp_path):
    repo = package(tmp_path, LIBRARY % OWN)
    result = run(repo)["C7.L2"]
    assert not result.ok and not result.not_applicable
    (repo / "Package.resolved").write_text("{}")
    assert run(repo)["C7.L2"].not_applicable.startswith("every dependency is the owner's own")


def test_a_third_party_package_needs_the_advisory_audit(tmp_path):
    repo = package(tmp_path, LIBRARY % f"{OWN}, {OTHER}")
    (repo / "Package.resolved").write_text("{}")
    result = run(repo)["C7.L2"]
    assert not result.ok and not result.not_applicable
    workflow(repo, "run: osv-scanner --lockfile Package.resolved\n")
    assert run(repo)["C7.L2"].ok


def test_docc_and_the_native_breakage_check_count(tmp_path):
    repo = package(tmp_path, LIBRARY % "")
    (repo / "fuzz").mkdir()
    workflow(
        repo,
        "matrix:\n  os: [macos, linux]\nrun: swift test --enable-code-coverage\n"
        "run: xcrun docc convert --warnings-as-errors\nrun: swift package diagnose-api-breaking-changes v0.0.1\nrun: replay the fuzz corpus\n",
    )
    result = run(repo)
    assert result["C6.L2"].ok
    assert result["C6.L3"].ok or result["C6.L3"].not_applicable.startswith("feature powersets")
