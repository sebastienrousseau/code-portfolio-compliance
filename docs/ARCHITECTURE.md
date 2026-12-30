<!-- SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com> -->
<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

# Architecture

The audit is a read-only, standard-library-only Python program. It finds
every git repository under a workspace, evaluates each against the 24
signals of the compliance matrix (`~/Code/AGENTS.md` section 5), and writes
four reports. It never changes a repository it audits.

## Data flow

```text
discover_repositories ─▶ audit_repository (one per repository) ─▶ write_reports
                          │
                          ├─ corpus: README, manifests and workflows, lowercased
                          ├─ checks_for ─▶ gather_evidence + applicability
                          │               └─ checks_c1 ... checks_c8
                          ├─ parse_declaration: .compliance.yml
                          ├─ readme_template_status
                          ├─ rewrite_safety: git status, embedding, forks
                          └─ plan_status: docs/IMPLEMENTATION-PLAN.md (advisory)
```

## Modules

| Module | Holds |
| :--- | :--- |
| `tools/audit_compliance.py` | The command line, repository discovery, the `.compliance.yml` declaration, the README template check, tier and score arithmetic, and one result per repository |
| `tools/compliance_checks.py` | `checks_for`: runs the eight category modules in order and returns the 24 checks |
| `tools/checks_common.py` | `Check` (pass, evidence, not-applicable reason), `gate` (a check made of parts), `Evidence` (the files read from one repository) and the file and git readers |
| `tools/checks_make.py` | The recipes, prerequisites and scripts a workflow reaches through `make`, so a check run that way is seen |
| `tools/checks_site.py` | Whether a repository is a static website, and whether a family's site serves another member's manual |
| `tools/checks_swift.py` | What a `Package.swift` declares: executable targets, whether they read arguments, a library product, whose packages it uses |
| `tools/checks_applicability.py` | `Applicability`: the reason, per kind of subject, that a check does not apply (no program, no package, no dependencies, no public API, no feature flags, a GitHub profile) |
| `tools/checks_c1.py` ... `tools/checks_c8.py` | One function per matrix category, returning its L1, L2 and L3 checks; `checks_c2.py` also holds the advisory plan check |
| `tools/compliance_report.py` | `audit.json`, `audit.csv`, `rewrite-queue.txt` and the Markdown summary |
| `tools/suite_rollout.py` | Stamps, checks and applies the suite conformance files (separate from the audit) |

## Data model

A `Check` is a frozen record of `ok`, `evidence` (what was looked for) and
`not_applicable` (a reason, or empty). A check is `n/a` only with a reason;
an `n/a` check satisfies its tier and is left out of the score. `gate`
builds a check from parts, each a pair of (found, reason it may be
missing): it passes when every part is found, is `n/a` when every missing
part has a reason, and fails otherwise.

The candidate tier is the highest level at which every check at or below
it passes or is `n/a`. The audit holds nothing between repositories except
the list of results, which the report module writes once at the end.

## Loading

The tool runs as `python3 tools/audit_compliance.py`, as an installed
console script (`audit-compliance`), or under `python -I`, where the
script's directory is not on `sys.path`. For the last case,
`audit_compliance.py` loads its sibling modules from their files in
dependency order (`SIBLINGS`), so each module's own imports resolve from
`sys.modules`. The wheel lists every module in `pyproject.toml`.

## Gates

`make check` is the single gate and what CI runs: ruff, shellcheck,
markdownlint and the README template check; the complexity ceilings
(`scripts/complexity_gate.py`); pip-audit; pytest under the line coverage
floor (`scripts/coverage_gate.py`, measured with `sys.monitoring`); the
API documentation of every module with pydoc (`scripts/api_docs.py`), which
fails on an import error or warning; the static manual
(`scripts/build_manual.py`: `docs/*.md` to HTML, the API pages and a 404
page, standard library only); and a package build. `make self-audit` runs the audit on this repository and
fails below the tier `.compliance.yml` declares.
