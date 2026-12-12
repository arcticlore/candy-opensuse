Name:           lnav
Version:        0.14.1
Release:        1%{?dist}
Summary:        Просмотр и анализ логов с автоопределением формата

License:        BSD-2-Clause
URL:            https://github.com/tstack/lnav
Source0:        lnav-%{version}-linux-musl-x86_64.zip
Source1:        lnav-%{version}-linux-musl-arm64.zip
%{!?_licensedir:%global _licensedir %{_datadir}/licenses}
%global debug_package %{nil}
%global _unpackaged_files_terminate_build 0


BuildRequires:  unzip

# NOTE: Статический musl-бинарь из релиза апстрима: в archive-тарболе нет configure (только autogen.sh), а сборка C++ из исходников тянет sqlite3/pcre2/libarchive/libcurl разных версий в TW и Leap.

%description
Просмотр и анализ логов с автоопределением формата

ВНИМАНИЕ: пакет из неофициального стороннего репозитория arcticlore/candy-opensuse.
Серийная (stable) сборка 163 пакетов для Tumbleweed и Leap 16.0; возможны редкие
поломки на свежих релизах апстрима — заводите issue, помидоры не кидаем.

WARNING: this package comes from an UNOFFICIAL third-party repository
(arcticlore/candy-opensuse). Stable channel, auto-updated from upstream releases;
expect occasional breakage only on brand-new upstream versions — file issues instead.
Don't throw tomatoes.

%prep
# официальный prebuilt-ассет из апстрим-релиза — сборка из исходников
# не выполняется, сеть в buildroot не используется

%build
# сборка не требуется: готовый бинарник из официального релиза

%install
mkdir -p %{buildroot}%{_bindir}
case %{_arch} in
  x86_64) T="%{SOURCE0}";;
  aarch64) T="%{SOURCE1}";;
  *) echo "%{name}: unsupported arch %{_arch}" >&2; exit 1;;
esac
TMPD=$(mktemp -d)
unzip -qq "$T" -d "$TMPD"
install -Dm0755 "$TMPD/lnav-%{version}/%{name}" %{buildroot}%{_bindir}/%{name}
install -Dm0644 "$TMPD/lnav-%{version}/lnav.1" %{buildroot}%{_mandir}/man1/%{name}.1
rm -rf "$TMPD"

mkdir -p %{buildroot}%{_licensedir}/%{name}
for f in LICEN[CS]E* COPYING* COPYRIGHT* NOTICE*; do [ -e "$f" ] && cp -p "$f" %{buildroot}%{_licensedir}/%{name}/ || true; done
%files
%{_bindir}/lnav
# лицензии нет: апстрим не кладёт её в бинарный архив
%{_mandir}/man1/%{name}.1*

%changelog
* Sat Sep 19 2026 candy-bot <candy@localhost> - 0.14.1-1
- Автосборка из апстрим-релиза (terminal-eye-candy pipeline)
