<!-- SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com> -->
<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

# Suite conformance files

Every Python repository in the suite (pain001, camt053, pacs008, acmt001,
bankstatementparser, iso20022-mcp and their siblings, 35 under
`~/Code/Public` today) vendors the same two test files:

- `tests/test_suite_conformance.py`: versioning, the coverage gate and the
  Python floor;
- `tests/test_suite_conformance_tooling.py`: the files every repository
  ships, its toolchain and its CI.

Each carries a `CANONICAL_SHA256` stamp and a
`test_this_file_is_the_canonical_copy` test that fails when the local copy
is edited, so no repository can quietly weaken a shared gate.

## Where they live

The canonical copies are in [`suite_conformance/`](../suite_conformance/)
in this repository, the single source of truth. A vendored copy is never
edited in place. `suite_conformance/ruff.toml` lints them with the suite's
settings (Python 3.10, 79 columns) and keeps `ruff format` off them, so the
bytes the suite pins never change here by accident. pytest does not collect
them in this repository.

## The tool

`tools/suite_rollout.py` has three commands:

| Command | What it does |
| --- | --- |
| `stamp` | Recompute and write each canonical file's `CANONICAL_SHA256`: the SHA-256 of the file with its stamp line blanked, as the self-check computes it. |
| `check ROOT` | For every repository up to three levels below `ROOT` (hidden directories skipped) whose `tests/` holds either file, report each copy as `identical`, `drifted` or `missing`. Read-only; exits 1 on any drift. |
| `apply REPO` | Copy both canonical files into `REPO/tests/`. Nothing else: no git, no branch, no version bump. |

`make suite-check` runs `check` against `~/Code/Public` (override with
`SUITE_ROOT=<dir>`). It is not part of `make check`, because CI has no
workspace. `check` reads working trees, so it reports what each clone has
checked out, not what an open pull request carries.

`make check` runs the tool's tests, including one that fails when a
canonical file is edited without `stamp`.

## Changing them

1. Edit the file under `suite_conformance/`.
2. Run `python3 tools/suite_rollout.py stamp`, then `make check`.
3. Optionally run the canonical copy against a suite repository before
   rolling it out:
   `SUITE_CONFORMANCE_ROOT=<repo> uv run pytest suite_conformance/`.
4. Merge the change here, then roll it out: in each suite repository, on
   its open release branch, run `python3 tools/suite_rollout.py apply
   <worktree>`, that repository's own gate, and commit there.
5. Run `make suite-check` once the copies are checked out; it exits 0 only
   when every copy is identical.
