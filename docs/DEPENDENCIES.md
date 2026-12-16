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
| `cachix/install-nix-action` | GitHub Action | `f0447bf06aa65bf41cbcb8dc59be1676534b620c` (v32.1.1) | `ci.yml` (packages-nix) |
| `fedora:44` | container image | `sha256:15da97ed9aa94dd3d92c3925eb89520f6c80e07ea7ee24cba848d1f8b6912b3e` | `ci.yml` (packages-linux) |
| `archlinux:latest` | container image | `sha256:375a401bb3c6376b37f40b6dfa25067db37ec78d0b7af67ae6315f43a0184a9d` | `ci.yml` (packages-linux) |
| nixpkgs | package set (CI only) | `0dc498bfe49baeb18b0f9891e800b53bb2603193` (nixos-26.05) | `ci.yml` (packages-nix) |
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

### 2026-12-16: distribution packages (D16)

- **Decided:** the owner chose `pkg/` distribution packages for C5.L2
  ("pkg/ packages"), modelled on sebastienrousseau/standards, reusing only
  the actions and images standards already pins, at the same pins.
- **What it adds:** CI only. `cachix/install-nix-action`, the `fedora:44`
  and `archlinux` images and the pinned nixpkgs build and install the
  packages; the runners' own `apt` and Homebrew install the others. The
  Python lockfile gains no package, and the packages depend only on
  Python 3.12 or later and git.
