#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Build the single-file audit-compliance command: a zipapp of the audit's modules.

The distribution packages install this one executable file. It holds the
modules the wheel ships (pyproject's only-include list, so the two cannot
drift) and a __main__.py that runs audit_compliance.main. Two builds of one
commit are byte-identical: entries are sorted, stored uncompressed, mode
0644, and dated SOURCE_DATE_EPOCH, or 1980-01-01, the earliest a ZIP holds.
"""

from __future__ import annotations

import argparse
import io
import os
import sys
import time
import tomllib
import zipapp
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTERPRETER = "/usr/bin/env python3"
MAIN = "import sys\n\nfrom audit_compliance import main\n\nsys.exit(main())\n"
ZIP_EPOCH = (1980, 1, 1, 0, 0, 0)


def modules(root: Path = ROOT) -> list[Path]:
    """The wheel's modules, from [tool.hatch.build.targets.wheel] only-include."""
    config = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    return sorted(root / name for name in config["tool"]["hatch"]["build"]["targets"]["wheel"]["only-include"])


def _entry(name: str, date_time: tuple[int, ...]) -> zipfile.ZipInfo:
    """A ZIP entry with fixed metadata: Unix, a regular file, mode 0644."""
    info = zipfile.ZipInfo(name, date_time)
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    return info


def archive(files: list[Path], epoch: int) -> bytes:
    """The ZIP of the modules, flat, and a __main__.py that runs the audit."""
    date_time = max(tuple(time.gmtime(epoch)[:6]), ZIP_EPOCH)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as zf:
        zf.writestr(_entry("__main__.py", date_time), MAIN)
        for path in sorted(files, key=lambda path: path.name):
            zf.writestr(_entry(path.name, date_time), path.read_bytes())
    return buffer.getvalue()


def build(out: Path, epoch: int) -> Path:
    """Write the executable zipapp to `out`, with a python3 shebang, mode 0755."""
    out.parent.mkdir(parents=True, exist_ok=True)
    zipapp.create_archive(io.BytesIO(archive(modules(), epoch)), out, interpreter=INTERPRETER)
    out.chmod(0o755)
    return out


def main(argv: list[str] | None = None) -> int:
    """Build the zipapp where --out says, dated SOURCE_DATE_EPOCH."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "audit-compliance", help="the file to write")
    args = parser.parse_args(argv)
    print(build(args.out, int(os.environ.get("SOURCE_DATE_EPOCH", "0"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
