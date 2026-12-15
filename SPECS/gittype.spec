Name:           gittype
Version:        0.10.2
Release:        1%{?dist}
Summary:        Тренажёр печати на коде твоих репозиториев
# ВНИМАНИЕ: экспериментальная сборка, может падать на отдельных архитектурах

License:        MIT
URL:            https://github.com/unhappychoice/gittype
Source0:        %{name}-%{version}.tar.gz
Source1:        %{name}-vendor-%{version}.tar.gz
%{!?_licensedir:%global _licensedir %{_datadir}/licenses}
%global debug_package %{nil}
%global _unpackaged_files_terminate_build 0


BuildRequires:  cargo
BuildRequires:  rust
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  perl

# NOTE: 20 грамматик tree-sitter (~9,4 МБ сжатых крейтов) плюс bundled SQLite — это десятки мегабайт сгенерированного C. Воркер COPR даёт 2 ядра, и под -O3 сборка дважды упиралась в 5-часовой таймаут (11371072, 11480500): оба раза её убивали на Compiling git2, когда зависимости почти кончились. %%build в openSUSE не экспортирует CFLAGS, поэтому крейт cc берёт -O прямо из профиля cargo: OPT_LEVEL=1 снижает оптимизацию и у rustc, и у GCC на parser.c. Для тренажёра печати -O1 неотличим от -O3.

%description
Тренажёр печати на коде твоих репозиториев

ВНИМАНИЕ: пакет из неофициального стороннего репозитория arcticlore/candy-opensuse.
Серийная (stable) сборка 163 пакетов для Tumbleweed и Leap 16.0; возможны редкие
поломки на свежих релизах апстрима — заводите issue, помидоры не кидаем.

WARNING: this package comes from an UNOFFICIAL third-party repository
(arcticlore/candy-opensuse). Stable channel, auto-updated from upstream releases;
expect occasional breakage only on brand-new upstream versions — file issues instead.
Don't throw tomatoes.

%prep
%autosetup -N -a1 -n gittype-0.10.2
mkdir -p .cargo
cat > .cargo/config.toml <<'EOF'
[source.crates-io]
replace-with = "vendored-sources"

[source.vendored-sources]
directory = "vendor"
EOF

%build
export CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16
export CARGO_PROFILE_RELEASE_DEBUG=0
export CARGO_PROFILE_RELEASE_LTO=false
export CARGO_PROFILE_RELEASE_OPT_LEVEL=1
cargo build --release --offline

%install
install -Dpm0755 target/release/gittype %{buildroot}%{_bindir}/gittype

mkdir -p %{buildroot}%{_licensedir}/%{name}
for f in LICEN[CS]E* COPYING* COPYRIGHT* NOTICE*; do [ -e "$f" ] && cp -p "$f" %{buildroot}%{_licensedir}/%{name}/ || true; done
%files
%{_licensedir}/%{name}

%{_bindir}/gittype

%changelog
* Sat Sep 19 2026 candy-bot <candy@localhost> - 0.10.2-1
- Автосборка из апстрим-релиза (terminal-eye-candy pipeline)
