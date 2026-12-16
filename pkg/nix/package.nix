# A nixpkgs expression (pkgs/by-name/co/code-portfolio-compliance/package.nix),
# built from the release's sdist; CI builds it with callPackage against nixpkgs.
{
  lib,
  python3Packages,
  fetchurl,
  git,
}:

python3Packages.buildPythonApplication rec {
  pname = "code-portfolio-compliance";
  version = "@VERSION@";
  pyproject = true;

  src = fetchurl {
    url = "https://github.com/sebastienrousseau/code-portfolio-compliance/releases/download/v${version}/code_portfolio_compliance-${version}.tar.gz";
    hash = "@SDIST_SRI@";
  };

  # The project pins its build backend exactly, newer than nixpkgs' may be;
  # build with nixpkgs' hatchling.
  postPatch = ''
    sed -i 's/"hatchling==[^"]*"/"hatchling"/' pyproject.toml
    grep -q '"hatchling"' pyproject.toml
  '';

  build-system = [ python3Packages.hatchling ];

  # The audit reads git status and git tag in each repository.
  makeWrapperArgs = [
    "--prefix"
    "PATH"
    ":"
    (lib.makeBinPath [ git ])
  ];

  nativeCheckInputs = [
    python3Packages.pytestCheckHook
    git
  ];

  enabledTestPaths = [
    "tests/test_virtualenvs.py"
    "tests/test_pipelines_pin.py"
  ];

  pythonImportsCheck = [ "audit_compliance" ];

  meta = {
    description = "Audit repositories against the portfolio compliance matrix";
    homepage = "https://github.com/sebastienrousseau/code-portfolio-compliance";
    changelog = "https://github.com/sebastienrousseau/code-portfolio-compliance/blob/v${version}/CHANGELOG.md";
    license = with lib.licenses; [
      mit
      asl20
    ];
    maintainers = @MAINTAINERS@;
    mainProgram = "audit-compliance";
  };
}
