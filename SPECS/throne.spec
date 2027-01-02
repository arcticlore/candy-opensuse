Name:           throne
Version:        1.5.1
Release:        2%{?dist}
Summary:        Прокси-клиент с графическим интерфейсом на Qt6: sing-box и Xray, маршрутизация, подписки

License:        GPL-3.0-or-later
URL:            https://github.com/throneproj/Throne
Source0:        Throne-%{version}-linux-amd64.zip
Source1:        Throne-%{version}-linux-arm64.zip
%{!?_licensedir:%global _licensedir %{_datadir}/licenses}
%global debug_package %{nil}
%global _unpackaged_files_terminate_build 0
%global __provides_exclude_from ^/opt/Throne/.*$
%global __requires_exclude_from ^/opt/Throne/.*$


Provides:       Throne = %{version}-%{release}
Obsoletes:      Throne < %{version}-%{release}
BuildRequires:  unzip
Requires:       (dbus-1 or dbus-libs or libdbus-1-3)
Requires:       (fontconfig or libfontconfig1)
Requires:       (freetype2 or freetype or libfreetype6)
Requires:       (glib2 or libglib-2_0-0)
Requires:       (libX11-6 or libX11)
Requires:       (libX11-xcb1 or libX11-xcb)
Requires:       (Mesa-libEGL1 or libglvnd-egl or libEGL1)
Requires:       (Mesa-libGL1 or libglvnd-glx or libGL1)
Requires:       (libxcb1 or libxcb)
Requires:       (libxkbcommon0 or libxkbcommon)
Requires:       (libstdc++6 or libstdc++)
Requires:       (libgcc_s1 or libgcc)

%description
Прокси-клиент с графическим интерфейсом на Qt6: sing-box и Xray, маршрутизация, подписки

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
mkdir -p %{buildroot}/opt/Throne
cp -a "$TMPD/Throne/." %{buildroot}/opt/Throne/
cat > %{buildroot}%{_bindir}/Throne <<'CANDY_WRAPPER'
#!/bin/sh
exec /opt/Throne/Throne "$@"
CANDY_WRAPPER
chmod 0755 %{buildroot}%{_bindir}/Throne
cat > %{buildroot}%{_bindir}/thronectl <<'CANDY_WRAPPER'
#!/bin/sh
exec /opt/Throne/thronectl "$@"
CANDY_WRAPPER
chmod 0755 %{buildroot}%{_bindir}/thronectl
install -Dm0644 "$TMPD/Throne/Throne.png" %{buildroot}%{_datadir}/icons/hicolor/256x256/apps/%{name}.png
mkdir -p %{buildroot}%{_datadir}/applications
cat > %{buildroot}%{_datadir}/applications/%{name}.desktop <<'CANDY_DESKTOP'
[Desktop Entry]
Type=Application
Name=Throne
Comment=Прокси-клиент (sing-box, Xray)
Exec=/opt/Throne/Throne %%U
Icon=%{name}
Terminal=false
Categories=Network;
StartupWMClass=Throne
CANDY_DESKTOP
rm -rf "$TMPD"

mkdir -p %{buildroot}%{_licensedir}/%{name}
for f in LICEN[CS]E* COPYING* COPYRIGHT* NOTICE*; do [ -e "$f" ] && cp -p "$f" %{buildroot}%{_licensedir}/%{name}/ || true; done
%files
%{_bindir}/Throne
%{_bindir}/thronectl
/opt/Throne
%{_datadir}/applications/%{name}.desktop
%{_datadir}/icons/hicolor/256x256/apps/%{name}.png

%changelog
* Sat Sep 19 2026 candy-bot <candy@localhost> - 1.5.1-2
- Автосборка из апстрим-релиза (terminal-eye-candy pipeline)
