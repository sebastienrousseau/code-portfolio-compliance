<!-- SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com> -->
<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

# Packaging

For anyone packaging the `audit-compliance` command.

- **Licence**: `MIT OR Apache-2.0`, at the user's option. Both texts ship
  as `LICENSE-MIT` and `LICENSE-APACHE`.
- **Toolchain**: Python 3.12 or later and `git`. No runtime dependencies.
- **Build**: `uv build` (hatchling) produces the wheel and sdist, which
  each release attaches.
- **Install**: `make DESTDIR=<stage> PREFIX=/usr install` installs the
  manual page, `share/man/man1/audit-compliance.1`, and one executable
  file, `bin/audit-compliance`: a zipapp of the modules the
  wheel ships, built with the standard library (`make zipapp`,
  `scripts/build_zipapp.py`). Two builds of one commit are byte-identical.
  The page is built from the argument parser (`make man`) and committed.
  There is no shell completion yet.
- **Running it**: an installed command cannot find the workspace from its
  install location, so pass `--root <workspace> --output <dir>`.

## Packages and recipes

`pkg/` holds one recipe per format. `make pkg` installs the command into
a staging tree with the licences, packs it as
`code-portfolio-compliance-<version>-unix.tar.gz`, byte-identical for the
same `SOURCE_DATE_EPOCH`, and renders each recipe against that tarball's
URL and SHA-256 into `build/pkg/` (`scripts/pkg.py`). Nothing generated is
committed.

| Format | Recipe | Built and installed in CI on |
| :--- | :--- | :--- |
| Debian, Ubuntu | `pkg/deb/control`, `copyright` | Ubuntu 24.04, with `apt` |
| Fedora, RHEL | `pkg/rpm/code-portfolio-compliance.spec` | Fedora 44, with `rpmbuild` and `dnf` |
| Arch (AUR) | `pkg/aur/PKGBUILD`, `.SRCINFO` | Arch, with `makepkg` and `pacman`; `.SRCINFO` must match `makepkg --printsrcinfo` |
| Homebrew | `pkg/brew/code-portfolio-compliance.rb` | macOS, `brew install` and `brew test` |
| Nix | `pkg/nix/package.nix`, built from the release sdist | nixpkgs 26.05, `nix-build`, with two test files run in the build |

The rendered recipes point at the release's own tarball
(`https://github.com/sebastienrousseau/code-portfolio-compliance/releases/download/v<version>/`),
so they work once that release carries it. Publishing them (a tap, the
AUR, nixpkgs) is the maintainer's step after a release.
[Repology](https://repology.org/project/code-portfolio-compliance/versions)
tracks where the package is carried.

## What is not provided

There is no container image: the command reads repositories in the
user's workspace, so a container would need the workspace mounted to do
anything, and would add nothing a package does not.
