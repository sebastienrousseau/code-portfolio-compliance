# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Checks a workflow runs through make are seen, a website is asked for what
applies to one, and a manual on the family's site counts."""

import checks_make
import compliance_checks as checks
import pytest

WORKFLOW = ".github/workflows/ci.yml"
MAKEFILE = """\
LINTER ?= npx markdownlint-cli2
# make coverage
check: docs style ## Everything
\t@true
docs:
\tScripts/docs.sh
style:
\t$(LINTER)
nested:
\t$(MAKE) style
coverage:
\tpytest --cov
"""


def write(root, files):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


def run(repo):
    return checks.checks_for(repo, "")


@pytest.mark.parametrize("call", ["make check", "make -s check V=1", "make nested docs"])
def test_what_make_reaches_from_a_workflow_is_read(tmp_path, call):
    write(tmp_path, {"Makefile": MAKEFILE, "Scripts/docs.sh": "# secret comment\ndocc convert\n"})
    text = checks_make.commands_behind_make(tmp_path, f"run: {call}\n")
    assert "markdownlint" in text and "docc convert" in text
    assert "secret comment" not in text


def test_a_target_no_workflow_calls_is_not_evidence(tmp_path):
    write(tmp_path, {"Makefile": MAKEFILE})
    assert "--cov" not in checks_make.commands_behind_make(tmp_path, "run: make check\n# run: make coverage\n")
    assert checks_make.commands_behind_make(tmp_path, "run: make sure\n") == ""


def test_targets_that_need_each_other_do_not_loop(tmp_path):
    write(tmp_path, {"Makefile": "a: b\n\techo one\nb: a\n\techo two\n"})
    assert checks_make.commands_behind_make(tmp_path, "run: make a").count("echo") == 2


SITE = {"wrangler.jsonc": '{"assets": {"directory": "./public"}, "routes": [{"pattern": "example.com/*"}]}', "content/tool.md": "x"}


def test_a_website_is_not_asked_for_what_only_an_installed_program_needs(tmp_path):
    result = run(write(tmp_path, SITE | {"Makefile": "", "GNUmakefile": ""}))
    for name in ("C3.L2", "C3.L3", "C5.L3", "C6.L3"):
        assert result[name].not_applicable, name


def test_a_website_still_needs_coverage_links_keys_and_provenance(tmp_path):
    result = run(write(tmp_path, SITE | {WORKFLOW: "run: lint\n"}))
    for name in ("C2.L3", "C4.L3", "C6.L1", "C6.L2", "C7.L2", "C7.L3"):
        assert not result[name].ok and not result[name].not_applicable, name


@pytest.mark.parametrize("extra", [{"Cargo.toml": "[package]"}, {"src/main.rs": "fn main() {}"}, {"wrangler.jsonc": "{}"}])
def test_a_program_or_a_plain_worker_is_not_a_website(tmp_path, extra):
    assert not checks.applicability(write(tmp_path, SITE | extra)).matrix


def member(tmp_path, link):
    return write(tmp_path / "Public/Rust/tool", {"README.md": f"[User guide]({link})", "docs/ARCHITECTURE.md": "x"})


def test_a_manual_the_family_site_deploys_counts(tmp_path):
    write(tmp_path / "Public/Web/site", SITE | {".github/workflows/deploy.yml": "uses: cloudflare/wrangler-action@x"})
    assert run(member(tmp_path, "https://example.com/tool/"))["C2.L2"].ok


@pytest.mark.parametrize("link", ["https://example.com/other/", "https://example.org/tool/", "https://example.com/"])
def test_a_manual_page_that_is_not_in_the_site_does_not_count(tmp_path, link):
    write(tmp_path / "Public/Web/site", SITE | {".github/workflows/deploy.yml": "uses: cloudflare/wrangler-action@x"})
    assert not run(member(tmp_path, link))["C2.L2"].ok


def test_a_site_that_nothing_deploys_does_not_count(tmp_path):
    write(tmp_path / "Public/Web/site", SITE)
    assert not run(member(tmp_path, "https://example.com/tool/"))["C2.L2"].ok
