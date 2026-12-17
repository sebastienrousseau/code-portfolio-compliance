#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Write the API documentation of every module in tools/ and scripts/ with pydoc.

Usage: api_docs.py [OUTPUT]   (default: build/api)

The same HTML as `python -m pydoc -w`, one page per module plus an index,
from the standard library alone. Any import error or warning fails the
build, so the pages always describe code that imports cleanly.
"""

from __future__ import annotations

import html
import importlib.util
import pydoc
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = sorted([*(ROOT / "tools").glob("*.py"), *(ROOT / "scripts").glob("*.py")])


def load(path: Path) -> object:
    """Import a module from its file, under its own name, with every warning an error."""
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    # pydoc lists a function only when inspect.getmodule finds its module in
    # sys.modules (Python 3.12 documents no function otherwise).
    sys.modules[path.stem] = module
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        spec.loader.exec_module(module)
    return module


def page(module: object) -> str:
    return pydoc.html.page(pydoc.describe(module), pydoc.html.document(module, module.__name__))


def index(names: list[str]) -> str:
    links = "".join(f'<li><a href="{html.escape(name)}.html">{html.escape(name)}</a></li>' for name in names)
    return pydoc.html.page("API documentation", f"<h1>API documentation</h1><ul>{links}</ul>")


def main(sources: list[Path], out: Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    failed = []
    for path in sources:
        try:
            (out / f"{path.stem}.html").write_text(page(load(path)), encoding="utf-8")
        except (ImportError, SyntaxError, Warning) as exc:  # a warning is raised as an error by load()
            failed.append(path.stem)
            print(f"api-docs: {path.stem}: {type(exc).__name__}: {exc}", file=sys.stderr)
    (out / "index.html").write_text(index([path.stem for path in sources if path.stem not in failed]), encoding="utf-8")
    print(f"api-docs: {len(sources) - len(failed)} of {len(sources)} modules written to {out}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(SOURCES, Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "api"))
