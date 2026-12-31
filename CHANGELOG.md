<!-- SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com> -->
<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions move
by 0.0.1 a release (see [docs/POLICIES.md](docs/POLICIES.md)).

## [Unreleased]

## [0.0.7] - 2026-12-31

### Added

- A manual page, `audit-compliance(1)`. `make man` builds it from the
  argument parser, a test compares it with `--help` both ways, and
  `make man-check` fails when it is out of date or `man` finds a fault. The
  wheel, `make install` and every package install it.
- `--version`, and a help text for `--output` and `--roots`.
- Swift packages are read as packages (`tools/checks_swift.py`). An
  executable target is a program, one that never reads the command line has
  nothing to complete, and a package with no library product has no public
  API. `Package.resolved` counts as a lockfile, DocC as API docs and
  `swift package diagnose-api-breaking-changes` as the API-breakage check.
  A package that uses only its owner's packages still needs the lockfile,
  not the advisory audit.
- Checks a workflow runs through `make` are seen (`tools/checks_make.py`):
  the recipes of the targets it calls, their prerequisites, and the
  repository's own scripts they start. A target no workflow calls, and a
  comment, are not evidence.
- A static website on Workers static assets is read as one
  (`tools/checks_site.py`). Completions, man pages, static binaries,
  packages, an OS matrix, API checks and fuzzing do not apply to it. Links,
  test coverage, a lockfile, signing keys, provenance and Scorecard do.
- A member's manual counts when the family's site, in the same workspace,
  has the page its README links to and a workflow that deploys it.
- Fuzzing for the text the audit reads from other repositories: the
  `.compliance.yml` declaration parser (now `declaration_from_text`, a
  pure function) and the README template checks. `make fuzz-atheris` runs
  Atheris on `fuzz/targets.py`; `make test` replays the committed corpus
  (`fuzz/corpus/`) without it. 300,000 runs found no failure. Clears
  Scorecard's Fuzzing alert.

### Changed

- The manual's deploy pins pipelines v0.0.8 (`bc5f32f`), which serves
  the site with a Content-Security-Policy; the manual has no inline
  script or style, so the policy allows only the site itself.

### Fixed

- `.devcontainer/` and `.clusterfuzzlite/` Dockerfiles no longer count as
  shipped programs: they build a development or fuzzing environment.
- A workspace crate with `publish = false` that no release workflow names
  no longer counts as a shipped program.
- A repository that ships no program is no longer asked for static
  binaries. Signing, provenance and the SBOM are still asked for.

## [0.0.6] - 2026-12-17

### Added

- `suite_conformance/` holds the canonical
  `test_suite_conformance.py` and `test_suite_conformance_tooling.py`
  that every Python repository in the suite vendors, as the
  single source of truth. Their docstrings and the self-check's failure
  message now name this repository and the tool, so both are restamped
  and every vendored copy is rolled out again.
- `tools/suite_rollout.py` with three commands: `stamp` writes each
  canonical file's `CANONICAL_SHA256`; `check ROOT` reports, per
  repository that vendors the files, whether each copy is identical,
  drifted or missing, and exits 1 on drift; `apply REPO` copies both
  files into `REPO/tests/`. `make suite-check` runs `check` against
  `~/Code/Public`; it is not part of `make check`, as CI has no
  workspace. `make check` now fails on a canonical file edited without
  restamping. See [docs/SUITE-CONFORMANCE.md](docs/SUITE-CONFORMANCE.md).
- An advisory implementation plan check under C2 (decisions D5 and D8;
  findings F5 and F12): `docs/IMPLEMENTATION-PLAN.md` must exist, be
  titled `<repository> - Plan`, carry the standards template's 14
  numbered sections in order, have an `As of` date within 30 days of the
  audit, and be as deep as the declared criticality asks, as standards'
  `scripts/check_plan.py` does (an `incubator` may cut any section but
  1, 2, 6, 10 and 11 to one line; `standard`, `core` or undeclared may
  cut a section only to "This section does not apply: <reason>."; `core`
  also needs a `docs/adr/` link in section 2's Made table). A
  family member may carry a pointer to its lead's plan instead. The check
  is reported, not scored: it moves no tier in this release. See
  [docs/PLAN-CHECK.md](docs/PLAN-CHECK.md). Over the workspace, 10 of 274
  repositories have a plan and none passes yet (nine use the older
  template; `kyberlib` lacks only an ADR link).
- **Report schema 3** (breaking by the policy in
  [docs/POLICIES.md](docs/POLICIES.md), additive in fact): each
  repository in `audit.json` gains a `plan` object, and the Markdown
  summary counts the plans that pass and are present. No field was
  removed, renamed or retyped.
- `make test` runs pytest under a line coverage floor of 94% for
  `tools/` (`scripts/coverage_gate.py`). Lines are recorded with
  `sys.monitoring` (Python 3.12 and later), so no coverage package is
  added; code run in a subprocess is not counted. Measured on adding it:
  94.4%.
- `make self-audit` (`scripts/self_audit.py`) runs the audit on this
  repository and fails while the candidate tier is below the tier
  `.compliance.yml` declares, listing the missing signals.
- `make api-docs` (`scripts/api_docs.py`, part of `make check` and CI)
  writes pydoc HTML for every module in `tools/` and `scripts/` into
  `build/api/`, with an index, and fails on any import error or warning.
- `make manual` (`scripts/build_manual.py`, part of `make check`) builds
  the static manual into `build/site/`: every `docs/*.md` page converted
  to HTML by a standard-library converter for the Markdown these docs
  use, the pydoc API pages of `tools/`, an index and a `noindex` 404
  page. Every page carries `© <year> Sebastien Rousseau` linked to
  sebastienrousseau.com (`rel="author"`).
- Distribution packages (D16): `pkg/` holds a Debian `control`, an RPM
  spec, an Arch `PKGBUILD` and `.SRCINFO`, a Homebrew formula and a Nix
  expression for the `audit-compliance` command. `make install` installs
  one standard-library zipapp of the audit's modules
  (`scripts/build_zipapp.py`); `make pkg` packs it with the licences as
  a reproducible tarball and renders the recipes against it
  (`scripts/pkg.py`, from sebastienrousseau/standards). CI builds and
  installs every package (`packages-linux`, `packages-brew`,
  `packages-nix`), with the actions and images standards pins.
  `docs/packaging.md` describes them; the README links Repology. The
  self-audit's C5.L2 moves from fail to n/a, and its tier from L1 to L2.
- `.github/workflows/docs.yml`: on `main` only, builds the manual with
  `make manual` and deploys it to Cloudflare Workers static assets at
  `compliance.sebastienrousseau.com` through pipelines' `docs.yml`
  (`type: static`, `build-command`, `host: cloudflare`). It is pinned to
  the head of pipelines PR #44 (v0.0.7 before release) and moves to the
  tag at release. It needs the owner's `CLOUDFLARE_API_TOKEN` and
  `CLOUDFLARE_ACCOUNT_ID` secrets and the domain's route.
- `.github/workflows/release.yml`: when a release is published, builds
  the sdist and the wheel from its tag, and with `make pkg` the package
  tarball the `pkg/` recipes download and the rendered recipes
  (`PKGBUILD`, `SRCINFO`, the Homebrew formula, the rpm spec and the Nix
  expression), and attaches them with a `SHA256SUMS` file
  (`gh release upload`). The tag, title and notes stay the
  maintainer's.
- `docs/ARCHITECTURE.md`: the modules, the data flow, the `Check` and
  `gate` data model, how the modules load under `python -I`, and the
  gates.
- `.github/workflows/scorecard.yml`: OpenSSF Scorecard on `main` and
  weekly, with `ossf/scorecard-action` v2.6.0 and
  `github/codeql-action/upload-sarif` v4.39.5 pinned to the SHAs
  sebastienrousseau/standards uses. Both actions are new to this
  repository; the owner approved both by name on 2026-12-16, as
  recorded in [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md), the new
  dependency inventory.

### Changed

- C7.L2 also requires every call to a `sebastienrousseau/pipelines`
  reusable workflow to be pinned to a full 40-character commit SHA with
  its release in a comment (`@<sha> # v0.0.6`), as decision D4 sets: a
  ref such as `@main`, `@v0.0.6`, a bare SHA or a SHA commented `# main`
  fails the check. A repository that calls no pipelines workflow is
  unaffected. The check's evidence string now reads "lockfile + advisory
  audit CI + pipelines calls pinned to a SHA". Measured over the
  workspace, C7.L2 moved to fail in 21 repositories (20 from pass, and
  `corral-sync` from `n/a`), all of which call pipelines at an unpinned
  or `# main` ref; candidate tier moved in one, `cloudcdn.pro` (L3 to L1).
- `.compliance.yml` declares `tier: L2` (standards plan item P0.9): the
  repository is public. Criticality stays `incubator`. The CI step names
  now say which checks `make lint` and `make deps-audit` run
  (markdownlint, the README template check, pip-audit), which the static
  audit reads. The self-audit moved from candidate L1 with 9 of 24
  signals to candidate L1 with 13 of 24: C1.L2, C4.L2, C7.L2 and C8.L2
  now pass, and C6.L2 with the pydoc API docs below. C2.L2 (a deployed
  manual) and C5.L2 (a container image) still fail.
- C2.L3 and C6.L2 count `pydoc` in a workflow as an API documentation
  build, beside rustdoc, Sphinx, MkDocs, TypeDoc and pkgsite: it is
  Python's own (owner's decision, 2026-12-16). Over the workspace only
  this repository moved (C6.L2, fail to pass).
- C2.L2 counts a manual deployed to Cloudflare Workers static assets,
  the portfolio's host for websites: a workflow naming `host: cloudflare`
  (pipelines' `docs.yml`) or `wrangler` now meets "deployed manual CI",
  beside GitHub Pages and the site generators. Over the workspace C2.L2
  moved from fail to pass in three repositories (`frontmatter-gen.github.io`,
  `nucleusflow.github.io`, `crypto-service`); no tier moved.

### Fixed

- C5.L2 no longer fails a repository whose only packaging is a container
  image for lacking Repology tracking: Repology tracks distro and registry
  packages, not images. The Repology part is `n/a` ("container images are
  not distro packages") when the repository has a `Dockerfile` or
  `Containerfile` and no other packaging: no `pkg/`, `packaging/`,
  `debian/`, `PKGBUILD`, `flake.nix`, `snap/` or `flatpak/`, no package
  manifest with a public API, and no publish step (`cargo publish`,
  `npm publish`, `twine upload`, `goreleaser` and others) in a workflow.
  Measured over the workspace (274 repositories under `public/` and
  `private/`), C5.L2 moved from fail to `n/a` in eight: `oss-fuzz` and the
  seven container-only `*dev` images (`godev`, `javadev`, `kotlindev`,
  `llamadev`, `pythondev`, `rustdev`, `swiftdev`); no candidate tier moved.
- C5.L2's container part is `n/a` ("a command-line tool shipped as
  distribution packages; a container image applies to services") when
  the repository has a `pkg/` or `packaging/` generator directory: the
  matrix asks for a container image only if applicable. Repology tracking
  stays required. No workspace repository moved: the one it would apply
  to, `standards`, has no Repology link yet.
- C4.L3 counts `actions/attest-build-provenance` (and
  `slsa-github-generator`) in a workflow as SLSA evidence: it writes an
  in-toto statement with the SLSA provenance predicate. The static
  binary part is `n/a` ("an interpreted program has no static binary;
  its distro-agnostic artefact is the wheel, zipapp or package") when
  every shipped program is a Python console script, a `__main__.py` or a
  Node bin (a container running one aside) and at least one is declared
  in `pyproject.toml` or `package.json`; signing, SLSA and an SBOM stay
  required. Over the 274 workspace repositories C4.L3 moved from fail to
  `n/a` in 23 (among them `standards` and the Python suite) and to pass
  in two (`oxml-cli`, `oxml-mcp`); no candidate tier moved.

- Program detection skips every virtualenv, not only `.venv`: any
  directory named `.venv*` or `venv`, or holding `pyvenv.cfg`. A
  virtualenv's packages (`pip/__main__.py` and the like) were counted as
  shipped programs, which kept the program-free reasons from applying.
  `SKIP_DIRS` is now matched on the folders inside the repository only,
  not on the path above it. Over the workspace one repository moved:
  `pain001.github.io` (its `.venv-test`), where C3.L2, C5.L2 and C5.L3
  went from fail to `n/a` and the candidate tier from L1 to L2.

### Dependencies

- ruff 0.17.5 to 0.17.6 (Dependabot #11).

## [0.0.5] - 2026-11-27

### Changed

- C3.L2 completions and C3.L3 manpages are `n/a` when every shipped
  program is a Python console script (or a Dockerfile running one) whose
  package, resolved in the repository, imports no argument parser
  (argparse, click, typer, docopt and others) and never mentions `argv`:
  a stdio server has no options to complete or generate a manpage from.
  Any other program, an entry point that does not resolve, or a script
  entry that is not a plain `"module:function"` string keeps the checks.
- A `package.json` with `"private": true` and no `bin`, `main`, `exports`,
  `module`, `browser`, `types`, `typings` or `workspaces` key only pins
  dev tooling: the API checks are `n/a`, and the completion, manpage and
  container reasons say so instead of "library or action".
- Measured over the full workspace (369 repositories), C3.L2 moved from
  fail to `n/a` in `Public/Python/bankstatementparser-lsp` (candidate
  tier L1 to L2), `acmt001-mcp`, `camt053-mcp` and `pain001-mcp` (tiers
  unchanged); C6.L2 (and C6.L3 for the first) moved from fail to `n/a`
  in `Public/Web/bankstatementparser.github.io` and
  `Public/Web/pain001.github.io` (both L1 to L2). Four more repositories
  changed only a reason string. `bankstatementparser-mcp`, which parses
  arguments with argparse, is unchanged. `schema_version` stays 2.

### Dependencies

- astral-sh/setup-uv 10.3.3 to 10.4.0 (Dependabot #9); ruff 0.17.3 to
  0.17.5 and complexipy 8.3.0 to 9.0.0 (Dependabot #8).

## [0.0.4] - 2026-11-06

### Fixed

- The README's install steps and the issue form name the repository's real
  location, `~/Code/Private/Python/code-portfolio-compliance`, not
  `Private/Other`.

### Changed

- A GitHub profile repository (origin `<account>/<account>`, and that
  account declared as `owner` in `.compliance.yml`) is audited as one: its
  README is the rendered profile, so the template check is `n/a` and the
  repository leaves the rewrite queue, where an agent following
  `~/Code/AGENTS.md` section 8 would have rewritten the profile into a
  project README. C1.L1 still requires the licence, C1.L2 README-enforcing
  CI and `SECURITY.md`; C1.L3 is `n/a`. `readme_template` gains the value
  `n/a`; no field is removed, renamed or retyped, so `schema_version`
  stays 2. The summary counts canonical READMEs among repositories where
  the template applies.
- A `pyproject.toml` with `[tool.uv] package = false` has no public API:
  the API checks are `n/a`.
- Measured over the full workspace (433 repositories), one moved:
  `Public/Python/sebastienrousseau` (C1.L1 and C1.L2 to pass, C1.L3 and
  C6.L2 to `n/a`, candidate tier L0 to L2). A first version keyed on the
  remote alone also moved `Forks/agentgateway`, an organisation repository;
  requiring the declared owner fixed that.

## [0.0.3] - 2026-11-03

### Changed

- `readme_template_status` and `audit_repository` are split into small
  functions (`readme_blocking_issue`, `heading_issues`, `score`,
  `missing_signals`, `rewrite_safety`). Results are identical for all 436
  repositories in the workspace.
- `complexity-baseline.json` is empty: every function is within the
  AGENTS.md ceilings.

### Added

- Tests for the README template check and for scoring and rewrite safety.

## [0.0.2] - 2026-11-03

### Changed

- The 24 checks moved from `checks_for` in `tools/audit_compliance.py` to
  `tools/compliance_checks.py`, split into evidence gathering, the
  not-applicable reasons and one function per category. Every check gives
  the same result as in 0.0.1 for all 436 repositories in the workspace.
- `checks_for` left `complexity-baseline.json`; two offenders remain
  (`audit_repository`, `readme_template_status`).

## [0.0.1] - 2026-11-03

First versioned release of the audit tool, previously an unversioned script.

### Added

- `pyproject.toml` with an `audit-compliance` entry point, licensed
  MIT OR Apache-2.0.
- `make check` (ruff, shellcheck, markdownlint, README template check,
  complexity ratchet, pip-audit, pytest, `uv build`) and the CI, DCO, PR
  base and Gitleaks workflows that run it.
- `scripts/complexity_gate.py` and `complexity-baseline.json`: the AGENTS.md
  complexity ceilings, with the three existing offenders baselined.
- Tests for C2.L1, the candidate tier, the four reports, the complexity
  ratchet and the command line.
- README to the portfolio template, with a demo rendered from
  `.github/demo.tape`, and the security, contributing, conduct and policy
  documents.

### Changed

- C2.L1 counts `scripts/` as a source surface. In the 435-repository
  workspace this moved C2.L1 from fail to pass in 44 repositories and
  changed nothing else.
- Report writing moved to `tools/compliance_report.py`; the reports are
  byte-identical.

### Fixed

- The tool raised `RuntimeError` outside a workspace even for `--help` or
  with `--root` given. The default root is now resolved only when needed,
  and a missing workspace is a usage error that names `--root`.

[Unreleased]: https://github.com/sebastienrousseau/code-portfolio-compliance/compare/v0.0.7...HEAD
[0.0.7]: https://github.com/sebastienrousseau/code-portfolio-compliance/compare/v0.0.6...v0.0.7
[0.0.6]: https://github.com/sebastienrousseau/code-portfolio-compliance/compare/v0.0.5...v0.0.6
[0.0.5]: https://github.com/sebastienrousseau/code-portfolio-compliance/compare/v0.0.4...v0.0.5
[0.0.4]: https://github.com/sebastienrousseau/code-portfolio-compliance/compare/v0.0.3...v0.0.4
[0.0.3]: https://github.com/sebastienrousseau/code-portfolio-compliance/compare/v0.0.2...v0.0.3
[0.0.2]: https://github.com/sebastienrousseau/code-portfolio-compliance/compare/v0.0.1...v0.0.2
[0.0.1]: https://github.com/sebastienrousseau/code-portfolio-compliance/releases/tag/v0.0.1
