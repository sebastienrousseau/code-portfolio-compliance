# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""What is read from websites: whether a repository is one, and whether a
family's site in the same workspace serves another member's manual."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from checks_common import paths_matching, read_text

WEBSITE = "a static website: nothing is installed or imported, and it reads no input"
WRANGLER = ("wrangler.jsonc", "wrangler.toml")
ASSETS = re.compile(r"[\"']?directory[\"']?\s*[:=]\s*[\"']")
ROUTE = re.compile(r"[\"']?pattern[\"']?\s*[:=]\s*[\"']([\w.-]+)")
MANUAL_LINK = re.compile(r"\[[^\]]*\b(?:guide|manual)\b[^\]]*\]\(https://([\w.-]+)/([\w/-]*?)/?\)", re.IGNORECASE)


def is_website(repo: Path, manifests: dict[str, str]) -> bool:
    """True for a Workers static-assets site with pages in content/ and no language manifest."""
    config = "\n".join(read_text(repo / name) for name in WRANGLER)
    return not any(manifests.values()) and bool(ASSETS.search(config)) and (repo / "content").is_dir()


@lru_cache(maxsize=8)
def _sites(public: Path) -> dict[str, Path]:
    """Each domain a site repository under Public/ routes in its wrangler file."""
    configs = paths_matching(public, [f"{depth}{name}" for depth in ("*/", "*/*/") for name in WRANGLER])
    return {domain: path.parent for path in configs for domain in ROUTE.findall(read_text(path))}


def manual_on_family_site(repo: Path, readme: str) -> bool:
    """True when the README links a guide or manual whose page is in the
    source of a site in this workspace that a workflow deploys."""
    public = next((folder for folder in repo.parents if folder.name == "Public"), None)
    for domain, page in MANUAL_LINK.findall(readme) if public else ():
        site = _sites(public).get(domain)
        if not site or not page:
            continue
        workflows = "\n".join(read_text(path) for path in paths_matching(site, [".github/workflows/*.yml"])).lower()
        if (site / "content" / f"{page}.md").is_file() and "wrangler" in workflows + read_text(site / "Makefile"):
            return True
    return False
