<!-- SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com> -->
<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

# Dependencies

The audit itself has no runtime dependency (`dependencies = []` in
`pyproject.toml`). Everything below is a development, build or CI
dependency. A new one needs the owner's approval by name, recorded here
(`~/Code/AGENTS.md` section 11).

## Inventory

| Dependency | Kind | Pin | Where |
| :--- | :--- | :--- | :--- |
| pytest | dev | 9.2.0 | `pyproject.toml`, `uv.lock` |
| ruff | dev | 0.17.7 | `pyproject.toml`, `uv.lock` |
| radon | dev | 6.0.1 | `pyproject.toml`, `uv.lock` |
| complexipy | dev | 9.0.0 | `pyproject.toml`, `uv.lock` |
| hatchling | build | 1.33.0 | `pyproject.toml` |
| markdownlint-cli2 | tool | 0.24.0 | `Makefile` (`npx`) |
| pip-audit | tool | 2.10.1 | `Makefile` (`uvx`) |
| gitleaks | tool | 8.30.1, SHA-256 checked | `.github/workflows/secret-scan.yml` |
| `actions/checkout` | GitHub Action | `3d3c42e5aac5ba805825da76410c181273ba90b1` (v7.0.1) | every workflow |
| `astral-sh/setup-uv` | GitHub Action | `36300bab3f61b84e19f32b6bd26b7897f3c7e951` (v10.4.2) | `ci.yml`, `release.yml` |
| `ossf/scorecard-action` | GitHub Action | `23f22cd43608bae7a1f1fa2603d7314dee9538a5` (v2.6.0) | `scorecard.yml` |
| `github/codeql-action/upload-sarif` | GitHub Action | `915412ff23e8b7659517e607487dbeae018f2934` (v4.39.5) | `scorecard.yml` |
| `sebastienrousseau/pipelines` `docs.yml` | reusable workflow (the owner's) | `a81e875386081e24315a149bc1e3d1ab311b1116` (v0.0.7 pre-release head) | `docs.yml` |

## Approvals

### 2026-12-16: OpenSSF Scorecard actions

- **Approved:** `ossf/scorecard-action` at
  `23f22cd43608bae7a1f1fa2603d7314dee9538a5` (v2.6.0), and
  `github/codeql-action/upload-sarif` at
  `915412ff23e8b7659517e607487dbeae018f2934` (v4.39.5).
- **By:** the owner, Sebastien Rousseau, by name, on 2026-12-16.
- **Why:** to run OpenSSF Scorecard on this audit tool (C7.L3, and the
  README's Scorecard badge). These are the same pins
  sebastienrousseau/standards and sebastienrousseau/pipelines already run.
- **What it adds:** two GitHub Actions in `.github/workflows/scorecard.yml`.
  The Python lockfile (`uv.lock`) gains no package.

### 2026-12-16: the manual on Cloudflare Workers

- **Decided:** the owner chose to deploy the manual to Cloudflare Workers
  static assets ("Workers, prepared"), through the owner's own reusable
  workflow `sebastienrousseau/pipelines/.github/workflows/docs.yml`.
- **Pin:** `a81e875386081e24315a149bc1e3d1ab311b1116`, the head of
  pipelines pull request #44 (v0.0.7 before its release), which adds the
  `build-command` input this repository needs. It moves to the v0.0.7
  tag's commit when that is released.
- **What it adds:** one reusable workflow, which in turn runs the actions
  pipelines pins (checkout, upload-pages-artifact, download-artifact and
  wrangler at its locked version). The Python lockfile gains no package.
