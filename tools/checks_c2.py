# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""C2 Documentation: the L1, L2 and L3 checks of category 2."""

from __future__ import annotations

from checks_applicability import Applicability
from checks_common import REQ, Check, Evidence, gate, paths_matching


def documentation_checks(ev: Evidence, na: Applicability) -> dict[str, Check]:
    source = ev.exists("src", "lib", "cmd", "app", "scripts", "Cargo.toml", "pyproject.toml", "package.json", "go.mod", "action.yml", "action.yaml")
    docs_dir = ev.is_dir("docs") or ev.is_dir("doc")
    architecture = ev.exists("ARCHITECTURE.md", "docs/ARCHITECTURE.md", "doc/ARCHITECTURE.md")
    manual_deploy = docs_dir and ev.in_workflows("pages", "mkdocs", "mdbook", "sphinx", "docusaurus", "vitepress", "hugo")
    adr = any(ev.is_dir(name) for name in ("docs/adr", "docs/adrs", "doc/adr"))
    migration_globs = ["MIGRATION*.md", "docs/*MIGRATION*.md", "doc/*MIGRATION*.md", "docs/migrating/*.md", "docs/migration/*.md"]
    migration = bool(paths_matching(ev.repo, migration_globs))
    link_check = ev.in_workflows("lychee", "linkcheck", "link-check", "markdown-link-check")
    api_docs = ev.in_workflows("rustdoc", "cargo doc", "sphinx", "mkdocs", "typedoc", "pkgsite")
    strict_api_docs = api_docs and ev.in_workflows("warnings", "-d warnings", "deny(warnings)", "missing_docs")
    return {
        "C2.L1": Check(bool(ev.readme and source), "README + source/documentation surface"),
        "C2.L2": Check(bool(docs_dir and manual_deploy and architecture), "docs root + deployed manual CI + ARCHITECTURE.md"),
        "C2.L3": gate("ADRs + link CI + migration guide + strict API docs", (adr, REQ), (link_check, REQ), (migration, REQ), (strict_api_docs, na.api)),
    }
