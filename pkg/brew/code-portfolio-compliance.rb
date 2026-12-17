class CodePortfolioCompliance < Formula
  include Language::Python::Shebang

  desc "Audit repositories against the portfolio compliance matrix"
  homepage "https://github.com/sebastienrousseau/code-portfolio-compliance"
  url "@URL@"
  sha256 "@SHA256@"
  license any_of: ["MIT", "Apache-2.0"]

  depends_on "python@3.15"

  def install
    rewrite_shebang detected_python_shebang, "bin/audit-compliance"
    bin.install "bin/audit-compliance"
  end

  test do
    assert_match "--root ROOT", shell_output("#{bin}/audit-compliance --help")
  end
end
