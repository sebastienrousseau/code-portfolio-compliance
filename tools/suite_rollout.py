#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Stamp, check and apply the shared suite conformance test files.

The canonical copies live in suite_conformance/ at the root of this
repository. Every Python repository in the suite vendors them, byte for
byte, as tests/test_suite_conformance.py and
tests/test_suite_conformance_tooling.py. Each file asserts its own bytes
against the CANONICAL_SHA256 stamp it carries.

  stamp         recompute and write each canonical file's stamp
  check ROOT    report, per repository under ROOT that vendors the files,
                whether each copy is byte-identical to the canonical one;
                exits 1 on any drift (read-only)
  apply REPO    copy both canonical files into REPO/tests/ (no git)
"""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import sys
from pathlib import Path

CANONICAL_DIR = Path(__file__).resolve().parents[1] / "suite_conformance"
NAMES = ("test_suite_conformance.py", "test_suite_conformance_tooling.py")

# The same normalisation the vendored self-check applies before hashing.
STAMP_LINE = re.compile(r"^CANONICAL_SHA256 = .*$", re.MULTILINE)
STAMP_SUFFIX = "  # fmt: skip # noqa: E501"

# Repositories are looked for at ROOT and up to this many levels below it
# (for example ~/Code/Public/Python/<repo>), never deeper and never under a
# hidden directory, so a virtualenv, a vendored tree or a worktree parked in
# .worktrees/ is not mistaken for a repository of its own.
SEARCH_DEPTH = 3


def digest(text: str) -> str:
    """The stamp a file should carry: SHA-256 of its text with the stamp line blanked."""
    blanked = STAMP_LINE.sub("CANONICAL_SHA256 = BLANK", text)
    return hashlib.sha256(blanked.encode("utf-8")).hexdigest()


def stamp_text(text: str) -> str:
    """Return `text` with its single stamp line set to the text's digest."""
    if len(STAMP_LINE.findall(text)) != 1:
        raise ValueError("expected exactly one CANONICAL_SHA256 line")
    line = f'CANONICAL_SHA256 = "{digest(text)}"{STAMP_SUFFIX}'
    return STAMP_LINE.sub(lambda _: line, text)


def stamp(directory: Path) -> list[str]:
    """Restamp each canonical file in `directory`; return the names rewritten."""
    rewritten = []
    for name in NAMES:
        path = directory / name
        text = path.read_text(encoding="utf-8")
        stamped = stamp_text(text)
        if stamped != text:
            path.write_text(stamped, encoding="utf-8")
            rewritten.append(name)
    return rewritten


def vendoring_repos(root: Path) -> list[Path]:
    """Every directory at most SEARCH_DEPTH below `root`, none hidden, whose tests/ holds either file."""
    found = set()
    for depth in range(SEARCH_DEPTH + 1):
        for name in NAMES:
            found.update(path.parent.parent for path in root.glob("*/" * depth + f"tests/{name}"))
    return sorted(repo for repo in found if not any(part.startswith(".") for part in repo.relative_to(root).parts))


def copy_status(repo: Path, name: str, canonical: Path) -> str:
    """`identical`, `drifted` or `missing`, for one vendored copy."""
    copy = repo / "tests" / name
    if not copy.is_file():
        return "missing"
    return "identical" if copy.read_bytes() == (canonical / name).read_bytes() else "drifted"


def check(root: Path, canonical: Path) -> dict[Path, dict[str, str]]:
    """The status of each copy, per repository under `root` that vendors the files."""
    return {repo: {name: copy_status(repo, name, canonical) for name in NAMES} for repo in vendoring_repos(root)}


def apply(repo: Path, canonical: Path) -> None:
    """Copy both canonical files into `repo`/tests/."""
    tests = repo / "tests"
    if not tests.is_dir():
        raise SystemExit(f"{repo}: no tests/ directory; is this a suite repository?")
    for name in NAMES:
        shutil.copyfile(canonical / name, tests / name)


def report(root: Path) -> int:
    """Print `check` for `root`, one line per repository; 1 if anything drifted."""
    results = check(root, CANONICAL_DIR)
    if not results:
        print(f"no repository under {root} vendors the suite conformance files")
        return 1
    drifted = 0
    for repo, statuses in results.items():
        drifted += any(status != "identical" for status in statuses.values())
        cells = "  ".join(f"{name}: {status}" for name, status in statuses.items())
        print(f"{repo.relative_to(root)}  {cells}")
    print(f"{len(results)} repositories, {drifted} with drift")
    return 1 if drifted else 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("stamp", help="restamp the canonical files")
    commands.add_parser("check", help="compare every vendored copy under ROOT").add_argument("root", type=Path)
    commands.add_parser("apply", help="copy the canonical files into REPO/tests/").add_argument("repo", type=Path)
    args = parser.parse_args(argv)
    if args.command == "check":
        return report(args.root.resolve())
    if args.command == "apply":
        apply(args.repo, CANONICAL_DIR)
        print(f"{args.repo}: copied {', '.join(NAMES)}")
        return 0
    rewritten = stamp(CANONICAL_DIR)
    print(f"restamped {', '.join(rewritten)}" if rewritten else "already stamped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
