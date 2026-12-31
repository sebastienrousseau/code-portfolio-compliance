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

.PHONY: help check lint readme-check complexity deps-audit test fuzz-atheris api-docs manual build zipapp man man-check install uninstall pkg demo audit self-audit baseline suite-check

help: ## List the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

check: lint complexity deps-audit test man-check api-docs manual build ## The gate: lint, complexity, advisories, tests, the manual page, API docs, the manual and a package build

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

FUZZ_RUNS ?= 200000
fuzz-atheris: ## Coverage-guided fuzzing of fuzz/targets.py with Atheris 3.1.0 (Linux x86-64, Python 3.12-3.14); the corpus replays in make test
	rm -rf build/corpus && mkdir -p build && cp -R fuzz/corpus build/corpus
	$(UV) --with atheris==3.1.0 python fuzz/fuzz_atheris.py -runs=$(FUZZ_RUNS) build/corpus

api-docs: ## pydoc HTML for every module in tools/ and scripts/ into build/api/; fails on an import error or warning
	$(UV) python scripts/api_docs.py build/api

manual: ## The static manual (docs/*.md, the API, a 404 page) into build/site/; standard library only, no uv needed
	python3 scripts/build_manual.py build/site

build: ## Build the sdist and wheel into dist/
	uv build --quiet

zipapp: ## The single-file audit-compliance command, build/audit-compliance (standard library only)
	python3 scripts/build_zipapp.py --out build/audit-compliance

# The manual page is built from the argument parser and
# man/audit-compliance.include. It is committed, so that the wheel and
# `make install` need no tool for it. MAN_EPOCH is the day its text last
# changed, 2026-12-31, in seconds.
MAN_EPOCH := 1798675200
MAN_PAGE  := man/audit-compliance.1

man: ## Build the manual page man/audit-compliance.1
	SOURCE_DATE_EPOCH=$(MAN_EPOCH) COLUMNS=80 PYTHONPATH=tools \
	  $(UV) python -c 'from argparse_manpage.cli import main; main()' \
	  --module audit_compliance --function build_parser --prog audit-compliance \
	  --project-name audit-compliance --version $(VERSION) \
	  --description "audit repositories against the portfolio compliance matrix" \
	  --manual-title "audit-compliance manual" --author "Sebastien Rousseau" \
	  --url https://github.com/sebastienrousseau/code-portfolio-compliance \
	  --include man/audit-compliance.include --output $(MAN_PAGE)

man-check: ## Fail when the manual page is out of date or man finds a fault
	mkdir -p build
	$(MAKE) --no-print-directory man MAN_PAGE=build/audit-compliance.1
	diff -u man/audit-compliance.1 build/audit-compliance.1
	@if ! man --version 2>/dev/null | grep -q '^man 2'; then \
	  echo "man-check: no man-db here, so the faults man finds are left to CI"; exit 0; fi; \
	said="$$(man --warnings -E UTF-8 -l -Tutf8 -Z man/audit-compliance.1 2>&1 >/dev/null)"; \
	test -z "$$said" || { echo "$$said"; exit 1; }

# The install contract the distribution packages build on:
#   make install                      to /usr/local
#   make DESTDIR=/tmp/stage install   staged, for packagers
PREFIX  ?= /usr/local
BINDIR  ?= $(PREFIX)/bin
MANDIR  ?= $(PREFIX)/share/man
VERSION := $(shell sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml)

install: zipapp ## Install audit-compliance and its manual page under DESTDIR/PREFIX
	install -d $(DESTDIR)$(BINDIR) $(DESTDIR)$(MANDIR)/man1
	install -m 644 man/audit-compliance.1 $(DESTDIR)$(MANDIR)/man1/audit-compliance.1
	install -m 755 build/audit-compliance $(DESTDIR)$(BINDIR)/audit-compliance

uninstall: ## Remove what install put under DESTDIR/PREFIX
	rm -f $(DESTDIR)$(BINDIR)/audit-compliance $(DESTDIR)$(MANDIR)/man1/audit-compliance.1

# The packages' inputs (scripts/pkg.py): the installed tree with the
# licences, packed as code-portfolio-compliance-<v>-unix.tar.gz, and the
# recipes in pkg/ rendered against it and the sdist (SDIST=, or built here),
# in build/pkg. URL_BASE= serves the tarball from elsewhere (CI: file://).
PKG_STAGE := build/pkg/stage

pkg: DESTDIR = $(PKG_STAGE)
pkg: PREFIX = /code-portfolio-compliance-$(VERSION)
pkg: ## Package tarball, deb root, rpm spec, PKGBUILD, Homebrew formula, Nix expression into build/pkg/
	rm -rf build/pkg
	$(MAKE) --no-print-directory install DESTDIR=$(DESTDIR) PREFIX=$(PREFIX)
	install -d $(PKG_STAGE)$(PREFIX)/share/licenses/code-portfolio-compliance
	install -m 644 LICENSE-APACHE LICENSE-MIT $(PKG_STAGE)$(PREFIX)/share/licenses/code-portfolio-compliance/
	$(if $(SDIST),,uv build --quiet --sdist --out-dir build/pkg/sdist)
	python3 scripts/pkg.py --stage $(PKG_STAGE) --out build/pkg $(if $(URL_BASE),--url-base $(URL_BASE)) \
	  --sdist $(or $(SDIST),build/pkg/sdist/code_portfolio_compliance-$(VERSION).tar.gz)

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
