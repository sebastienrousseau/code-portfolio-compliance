# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
#
# Dev tasks. `make check` is the single gate: it runs everything CI runs.
# Needs uv (mise use uv) and Node for markdownlint-cli2; `make demo` needs vhs.

SHELL := bash
.SHELLFLAGS := -euo pipefail -c
.DEFAULT_GOAL := help

PY_FILES := $(wildcard tools/*.py scripts/*.py tests/*.py suite_conformance/*.py)
MARKDOWNLINT ?= npx --yes markdownlint-cli2@0.24.0
UV ?= uv run --locked --quiet
SUITE_ROOT ?= $(HOME)/Code/Public

.PHONY: help check lint readme-check complexity deps-audit test api-docs manual build demo audit self-audit baseline suite-check

help: ## List the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

check: lint complexity deps-audit test api-docs manual build ## The gate: lint, complexity, advisories, tests, API docs, the manual and a package build

lint: readme-check ## ruff check, ruff format --check, markdownlint and the README template check
	$(UV) ruff check .
	$(UV) ruff format --check .
	shellcheck scripts/*.sh
	$(MARKDOWNLINT)

readme-check: ## README follows ~/Code/README-TEMPLATE.md (checked by the audit itself)
	$(UV) python scripts/readme_check.py

complexity: ## Per-function ceilings against complexity-baseline.json
	$(UV) python scripts/complexity_gate.py $(PY_FILES)

deps-audit: ## pip-audit the locked dependencies against known advisories
	uv export --locked --quiet --no-hashes --no-emit-project --format requirements-txt | uvx --quiet pip-audit@2.10.1 --strict -r /dev/stdin

test: ## pytest under the coverage gate: tools/ line coverage at or above its floor
	$(UV) python scripts/coverage_gate.py -q

api-docs: ## pydoc HTML for every module in tools/ and scripts/ into build/api/; fails on an import error or warning
	$(UV) python scripts/api_docs.py build/api

manual: ## The static manual (docs/*.md, the API, a 404 page) into build/site/; standard library only, no uv needed
	python3 scripts/build_manual.py build/site

build: ## Build the sdist and wheel into dist/
	uv build --quiet

demo: ## Re-render .github/demo.gif from .github/demo.tape (needs vhs)
	vhs .github/demo.tape

audit: ## Audit the workspace and regenerate reports/ (never edit them by hand)
	python3 tools/audit_compliance.py

self-audit: ## The audit run on this repository; fails below the tier .compliance.yml declares (not in check yet)
	$(UV) python scripts/self_audit.py

suite-check: ## Every vendored suite conformance copy under SUITE_ROOT matches suite_conformance/ (needs the workspace; not in CI)
	$(UV) python tools/suite_rollout.py check $(SUITE_ROOT)

baseline: ## Rewrite complexity-baseline.json after an offender shrinks
	$(UV) python scripts/complexity_gate.py --write $(PY_FILES)
