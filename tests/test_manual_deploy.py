# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""C2.L2: a manual deployed by CI to Cloudflare Workers static assets (the
portfolio's host for websites) counts as much as one on GitHub Pages."""

from pathlib import Path

import audit_compliance as audit
import pytest

PIPELINES = """jobs:
  docs:
    uses: sebastienrousseau/pipelines/.github/workflows/docs.yml@{sha} # v0.0.7
    with:
      type: static
      host: cloudflare
      domain: docs.example.com
""".format(sha="0" * 40)
WRANGLER = "jobs:\n  docs:\n    steps:\n      - run: npx wrangler@4 deploy\n"


def documented(repo: Path, workflow: str) -> Path:
    (repo / "docs").mkdir()
    (repo / "docs" / "ARCHITECTURE.md").write_text("# Architecture\n")
    (repo / ".github" / "workflows").mkdir(parents=True)
    (repo / ".github" / "workflows" / "docs.yml").write_text(workflow)
    return repo


def c2_l2(repo: Path) -> bool:
    return audit.checks_for(repo, audit.corpus(repo))["C2.L2"].ok


@pytest.mark.parametrize("workflow", [PIPELINES, WRANGLER])
def test_a_manual_deployed_to_workers_counts(tmp_path, workflow):
    assert c2_l2(documented(tmp_path, workflow))


def test_a_workflow_naming_no_host_does_not(tmp_path):
    assert not c2_l2(documented(tmp_path, "jobs:\n  docs:\n    steps:\n      - run: make manual\n"))


def test_this_repository_deploys_its_manual():
    assert c2_l2(Path(__file__).resolve().parents[1])
