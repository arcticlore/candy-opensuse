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


BuildRequires:  cargo1.98
BuildRequires:  rust1.98
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  perl

# NOTE: Пин на rustc 1.98: в 1.99 пришла регрессия времени компиляции, которая бьёт именно по финальному крейту gittype. Замеры на 2 ядрах, один и тот же vendored-архив 0.10.5, профиль release по умолчанию: 1.98.1 — вся сборка 5 мин 23 с и рабочий бинарник; 1.99.0 — финальный крейт шёл >24 мин и не закончился; 1.100.1 — >31 мин. Зависимости (296 крейтов) во всех трёх случаях собираются за 4-5 мин, то есть висит только сам gittype. На COPR это трижды упиралось в 5-часовой таймаут (11371072, 11480500, 11495685). Прежние гипотезы проверены и отвергнуты: грамматики tree-sitter компилируются за секунды (17 МБ parser.c = 1,9 с), а CARGO_PROFILE_RELEASE_OPT_LEVEL=1 не дал ничего — логи сборок с ним и без него совпали побайтово, поэтому эти build_env убраны. rust1.98/cargo1.98 есть и в Tumbleweed (1.98.1), и в Leap 16.0 (1.98.0). Снять пин, когда апстрим rust починит регрессию.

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
rustc --version
cargo --version
case "$(rustc --version)" in
  *" 1.98."*) ;;
  *) echo "ОШИБКА: ожидался rustc 1.98.x, получен $(rustc --version)" >&2; exit 1 ;;
esac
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
