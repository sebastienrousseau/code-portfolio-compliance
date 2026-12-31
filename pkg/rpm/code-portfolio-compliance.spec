Name:           code-portfolio-compliance
Version:        @VERSION@
Release:        1%{?dist}
Summary:        Audit repositories against the portfolio compliance matrix
License:        MIT OR Apache-2.0
URL:            https://github.com/sebastienrousseau/code-portfolio-compliance
Source0:        @URL@
BuildArch:      noarch
Requires:       python3 >= 3.12
Requires:       git

%description
audit-compliance reads every repository under a workspace, scores each
against the 24 signals of the portfolio compliance matrix (eight
categories at three tiers), and writes Markdown, CSV and JSON reports.
It only reads the repositories it audits.

%prep
%setup -q -n code-portfolio-compliance-%{version}

%build

%install
mkdir -p %{buildroot}%{_prefix}
cp -a bin share %{buildroot}%{_prefix}/
rm -rf %{buildroot}%{_datadir}/licenses

%files
%license share/licenses/code-portfolio-compliance/LICENSE-APACHE share/licenses/code-portfolio-compliance/LICENSE-MIT
%{_bindir}/audit-compliance
%{_mandir}/man1/audit-compliance.1*
