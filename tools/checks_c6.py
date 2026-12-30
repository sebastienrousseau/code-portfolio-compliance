# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""C6 CI Quality Gates: the L1, L2 and L3 checks of category 6."""

from __future__ import annotations

from pathlib import Path

from checks_applicability import Applicability
from checks_common import API_DOC_TOOLS, SKIP_DIRS, Check, Evidence, gate, read_text


def _has_go_fuzz_targets(repo: Path) -> bool:
    if not (repo / "go.mod").is_file():
        return False
    return any("func Fuzz" in read_text(path) for path in repo.rglob("*_test.go") if not SKIP_DIRS.intersection(path.parts))


def ci_checks(ev: Evidence, na: Applicability) -> dict[str, Check]:
    lint = ev.in_workflows("lint", "clippy", "ruff", "golangci-lint", "eslint", "biome")
    fmt = ev.in_workflows("format", "fmt", "rustfmt", "prettier", "ruff format")
    tests = ev.in_workflows(" test", "test ", "pytest", "cargo test", "go test", "npm test", "vitest", "smoke")
    matrix = "matrix:" in ev.workflows and ev.in_workflows("os:", "toolchain", "rust:", "python-version", "node-version", "go-version")
    coverage = ev.in_workflows("coverage", "codecov", "coveralls", "tarpaulin", "llvm-cov")
    api_docs = ev.in_workflows(*API_DOC_TOOLS)
    api_break = ev.in_workflows("semver-check", "cargo-semver", "griffe", "api-extractor", "apidiff", "gorelease", "diagnose-api-breaking-changes")
    fuzz = (ev.is_dir("fuzz") or _has_go_fuzz_targets(ev.repo)) and ev.in_workflows("fuzz", "corpus")
    powerset = ev.in_workflows("powerset", "all-features", "feature matrix", "hack check")
    return {
        "C6.L1": Check(bool(ev.has_workflows and lint and fmt and tests), "CI lint + format + tests"),
        "C6.L2": gate("OS/toolchain matrix + coverage + API docs", (matrix, na.matrix or na.code), (coverage, na.code), (api_docs, na.api)),
        "C6.L3": gate("API breakage + fuzz replay + feature powerset", (api_break, na.api), (fuzz, na.fuzz or na.code), (powerset, na.powerset)),
    }
