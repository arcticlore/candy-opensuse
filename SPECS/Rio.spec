Name:           Rio
Version:        0.5.28
Release:        1%{?dist}
Summary:        Hardware-accelerated terminal emulator focused on typography
# ВНИМАНИЕ: экспериментальная сборка, может падать на отдельных архитектурах

License:        MIT
URL:            https://github.com/raphamorim/rio
Source0:        %{name}-%{version}.tar.gz
Source1:        %{name}-vendor-%{version}.tar.gz
%{!?_licensedir:%global _licensedir %{_datadir}/licenses}
%global debug_package %{nil}
%global _unpackaged_files_terminate_build 0


BuildRequires:  cargo
BuildRequires:  rust
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  cargo-packaging
BuildRequires:  fontconfig-devel
BuildRequires:  glslang-devel
BuildRequires:  pkgconf-pkg-config

# NOTE: Апстрим объявляет rust-version 1.99.1, в Tumbleweed 1.99.0 — расхождение в патч-версии, поэтому собираем с --ignore-rust-version.

%description
Hardware-accelerated terminal emulator focused on typography

ВНИМАНИЕ: пакет из неофициального стороннего репозитория arcticlore/candy-opensuse.
Серийная (stable) сборка 163 пакетов для Tumbleweed и Leap 16.0; возможны редкие
поломки на свежих релизах апстрима — заводите issue, помидоры не кидаем.

WARNING: this package comes from an UNOFFICIAL third-party repository
(arcticlore/candy-opensuse). Stable channel, auto-updated from upstream releases;
expect occasional breakage only on brand-new upstream versions — file issues instead.
Don't throw tomatoes.

%prep
%autosetup -N -a1 -n rio-0.5.28
mkdir -p .cargo
cat > .cargo/config.toml <<'EOF'
[source.crates-io]
replace-with = "vendored-sources"

[source.vendored-sources]
directory = "vendor"
EOF

%build
cargo build --release --offline --ignore-rust-version

%install
install -Dpm0755 target/release/rio %{buildroot}%{_bindir}/rio

mkdir -p %{buildroot}%{_licensedir}/%{name}
for f in LICEN[CS]E* COPYING* COPYRIGHT* NOTICE*; do [ -e "$f" ] && cp -p "$f" %{buildroot}%{_licensedir}/%{name}/ || true; done
%files
%{_licensedir}/%{name}

%{_bindir}/rio

%changelog
* Sat Sep 19 2026 candy-bot <candy@localhost> - 0.5.28-1
- Автосборка из апстрим-релиза (terminal-eye-candy pipeline)
