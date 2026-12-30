# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""What a workflow runs through `make`: the recipes of the targets it calls,
their prerequisites, and the repository's own scripts those recipes start."""

from __future__ import annotations

import re
from pathlib import Path

from checks_common import read_text

COMMENT = re.compile(r"(?m)^\s*#.*$")
MAKE_CALL = re.compile(r"(?:^|[\s;&|(])(?:make|\$\(MAKE\))((?:[ \t]+[\w./:=+\"'${}()-]+)+)", re.MULTILINE)
RULE = re.compile(r"(?m)^([A-Za-z][\w .-]*?):(?!=)([^=\n]*)\n((?:\t.*\n?)*)")
VARIABLE = re.compile(r"(?m)^([A-Z][A-Z0-9_]*)\s*[?:]?=\s*(.*)$")
SCRIPT = re.compile(r"(?<![\w./-])(?:\./)?([\w-]+(?:/[\w.-]+)*\.(?:sh|py|mjs|js))\b")


def _targets(text: str) -> list[str]:
    """The targets of every `make` call; options and VAR=value are no targets."""
    words = [word for call in MAKE_CALL.findall(text) for word in call.split()]
    return [word for word in words if not word.startswith("-") and "=" not in word]


def _rules(makefile: str) -> dict[str, tuple[list[str], str]]:
    """Each target with its prerequisites and its recipe, variables written out."""
    variables = dict(VARIABLE.findall(makefile))
    rules: dict[str, tuple[list[str], str]] = {}
    for names, needs, recipe in RULE.findall(makefile):
        for name, value in variables.items():
            recipe = recipe.replace(f"$({name})", value)
        for name in names.split():
            rules[name] = (needs.split("#")[0].split(), recipe)
    return rules


def _reached(rules: dict[str, tuple[list[str], str]], wanted: list[str]) -> str:
    seen: set[str] = set()
    recipes: list[str] = []
    while wanted:
        target = wanted.pop()
        if target in seen or target not in rules:
            continue
        seen.add(target)
        needs, recipe = rules[target]
        recipes.append(recipe)
        wanted += needs + _targets(recipe)
    return "\n".join(recipes)


def commands_behind_make(repo: Path, workflows: str) -> str:
    """The recipes the workflows reach, and the scripts in the repository they start, without comments."""
    makefile = "\n".join(read_text(repo / name) for name in ("GNUmakefile", "Makefile"))
    recipes = _reached(_rules(COMMENT.sub("", makefile)), _targets(COMMENT.sub("", workflows)))
    scripts = sorted({repo / name for name in SCRIPT.findall(recipes)})
    return "\n".join([recipes, *(COMMENT.sub("", read_text(path)) for path in scripts)])
