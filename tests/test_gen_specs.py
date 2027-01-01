#!/usr/bin/env python3
"""test_gen_specs.py — тесты генератора RPM-спеков."""
import os, sys, json, pytest, tempfile, shutil
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bin"))


def sample_go_package(pkgs_json):
    """Имя любого включённого go-пакета из каталога.

    Раньше тесты прибивали сюда конкретное имя, и каталог нельзя было
    почистить, не уронив их: пакет выбывает (скажем, его начинает
    поставлять сам дистрибутив) — и тест падает с KeyError, хотя
    gen_specs.py при этом полностью исправен.
    """
    for p in pkgs_json["packages"]:
        if p.get("eco") == "go" and p.get("enabled", True) is not False:
            return p["name"]
    raise AssertionError("в pkgs.json нет ни одного включённого go-пакета")


class TestGenSpecs:
    """Тесты для gen_specs.py"""

    def test_import(self):
        """Модуль импортируется без ошибок"""
        import gen_specs
        assert hasattr(gen_specs, 'main') or hasattr(gen_specs, 'generate')

    def test_ecosystem_coverage(self, pkgs_json):
        """Все экосистемы в pkgs.json поддерживаются генератором"""
        supported_ecos = {"cargo", "go", "npm", "gem", "nim", "zig", "prebuilt",
                         "python-pkg", "python-script", "script",
                         "c-custom", "c-make", "c-cmake", "c-autotools", "meson", "custom"}
        actual_ecos = set(p.get("eco", "") for p in pkgs_json["packages"])
        unsupported = actual_ecos - supported_ecos
        assert not unsupported, f"Неподдерживаемые экосистемы: {unsupported}"

    def test_all_packages_have_required_fields(self, pkgs_json):
        """Все пакеты имеют обязательные поля"""
        required = {"name", "eco"}
        for pkg in pkgs_json["packages"]:
            if not pkg.get("enabled", True):
                continue
            missing = required - set(pkg.keys())
            assert not missing, f"Пакет {pkg.get('name')}: нет полей {missing}"

    def test_no_duplicate_names(self, pkgs_json):
        """Нет дублирующихся имён пакетов"""
        names = [p["name"] for p in pkgs_json["packages"]]
        dupes = [n for n in names if names.count(n) > 1]
        assert not dupes, f"Дублирующиеся имена: {set(dupes)}"

    def test_versions_are_strings(self, pkgs_json):
        """Версии — строки (не числа)"""
        for pkg in pkgs_json["packages"]:
            if "ver" in pkg:
                assert isinstance(pkg["ver"], str), \
                    f"Пакет {pkg['name']}: ver={pkg['ver']!r} должен быть строкой"

    def test_br_is_list(self, pkgs_json):
        """BuildRequires — список"""
        for pkg in pkgs_json["packages"]:
            if "br" in pkg:
                assert isinstance(pkg["br"], list), \
                    f"Пакет {pkg['name']}: br должен быть списком"

    def test_no_empty_names(self, pkgs_json):
        """Нет пакетов с пустым именем"""
        for pkg in pkgs_json["packages"]:
            assert pkg.get("name"), "Пакет с пустым именем"

    def test_chroots_not_empty(self, pkgs_json):
        """Список чрутов не пуст"""
        chroots = pkgs_json.get("project", {}).get("chroots", [])
        assert len(chroots) > 0, "Нет чрутов в конфигурации"

    def test_copr_name_format(self, pkgs_json):
        """Имя COPR репо в правильном формате"""
        name = pkgs_json.get("project", {}).get("copr_name", "")
        assert "/" in name, f"COPR имя должно содержать '/': {name}"
        owner, project = name.split("/", 1)
        assert owner and project, f"Неполное COPR имя: {name}"

    def test_cargo_body_no_fedora_macros(self, sample_pkg):
        """openSUSE: в cargo-спеке не должно быть Fedora-макросов %cargo_*"""
        import gen_specs
        m = gen_specs.Package(**sample_pkg)
        body = gen_specs.body_cargo(m, list(sample_pkg.get("br", [])), [])
        for macro in ("%cargo_prep", "%cargo_build", "%cargo_install", "cargo-rpm-macros"):
            assert macro not in body, f"Скрыт Fedora-макрос {macro} в cargo-бэкенде"
        assert "cargo build --release --offline" in body, "нет offline-сборки"
        assert "replace-with = \"vendored-sources\"" in body, "нет vendored-sources"

    def test_cargo_body_installs_binary(self, sample_pkg):
        """cargo-бэкенд ставит бинарники через install -Dpm0755"""
        import gen_specs
        m = gen_specs.Package(**sample_pkg)
        body = gen_specs.body_cargo(m, [], [])
        assert "install -Dpm0755 target/release/" in body, "нет установки из target/release"
        assert f"%{{_bindir}}/{sample_pkg['bins'][0]}" in body, \
            f"нет %{{_bindir}}/{sample_pkg['bins'][0]} в %files"

    def test_crabfetch_055_binary_rename_is_pinned(self, pkgs_json):
        """CrabFetch 0.5.5 builds crab-fetch but keeps the public crabfetch command."""
        import gen_specs
        assert next(x for x in pkgs_json["packages"] if x["name"] == "CrabFetch")
        meta = gen_specs.make_meta(gen_specs.load_pkgs(Path(ROOT) / "pkgs.json"))
        spec = gen_specs.render("CrabFetch", "0.5.5", meta)
        assert "install -Dpm0755 target/release/crab-fetch %{buildroot}%{_bindir}/crabfetch" in spec
        assert "%{_bindir}/crabfetch" in spec
        assert "%{_bindir}/crab-fetch" not in spec
        assert "License:        Apache-2.0" in spec

    THRONE = {
        "name": "Throne", "eco": "prebuilt", "host": "github",
        "slug": "throneproj/Throne", "ver": "1.4.6", "tagp": "",
        "topdir": "Throne", "bins": ["Throne", "thronectl"],
        "assets": {"x86_64": "Throne-%{version}-linux-amd64.zip",
                   "aarch64": "Throne-%{version}-linux-arm64.zip"},
        "bundle": {"root": "Throne", "dest": "/opt/Throne",
                   "exec": ["Throne", "thronectl"], "icon": "Throne.png",
                   "desktop": {"name": "Throne", "comment": "Прокси-клиент",
                               "exec": "Throne", "categories": "Network;",
                               "wmclass": "Throne"}},
    }

    def test_prebuilt_body_no_build_no_network(self, pkgs_json):
        """prebuilt-бэкенд: без zig/сборки/BR, ассеты по %{_arch}, оба SOURCE в files"""
        import gen_specs
        p = {"name": "linuxwave", "eco": "prebuilt", "host": "github",
             "slug": "orhun/linuxwave", "ver": "0.4.0", "tagp": "v",
             "topdir": "%{name}-%{version}", "bins": ["linuxwave"],
             "assets": {"x86_64": "linuxwave-%{version}-x86_64-linux.tar.gz",
                        "aarch64": "linuxwave-%{version}-aarch64-linux.tar.gz"},
             "man1": True}
        m = gen_specs.Package(**p)
        body = gen_specs.body_prebuilt(m, [], [])
        assert "zig " not in body and "BuildRequires" not in body
        assert "case %{_arch} in" in body
        assert 'x86_64) T="%{SOURCE0}";;' in body
        assert 'aarch64) T="%{SOURCE1}";;' in body
        assert "tar -xzf" in body
        assert "%{_bindir}/linuxwave" in body
        assert "%{_mandir}/man1/%{name}.1*" in body

    def test_prebuilt_bundle_keeps_tree_and_wraps_binaries(self, pkgs_json):
        """bundle-режим: каталог приложения переносится целиком, в bin — обёртки.

        Throne приезжает Qt-бандлом: бинарь ищет свои библиотеки по
        RUNPATH $ORIGIN/usr/lib, поэтому дерево нельзя растаскивать по
        _bindir/_libdir — иначе приложение не стартует.
        """
        import gen_specs
        m = gen_specs.Package(**self.THRONE)
        body = gen_specs.body_prebuilt(m, ["unzip"], [])
        assert 'unzip -qq "$T" -d "$TMPD"' in body
        assert 'cp -a "$TMPD/Throne/." %{buildroot}/opt/Throne/' in body
        assert "exec /opt/Throne/Throne \"$@\"" in body
        assert "exec /opt/Throne/thronectl \"$@\"" in body
        assert "/opt/Throne" in body.split("%files")[1]
        assert "%{_bindir}/Throne" in body.split("%files")[1]
        # одиночный бинарь из архива в bundle-режиме не устанавливается
        assert 'install -Dm0755 "$TMPD/Throne/%{name}"' not in body

    def test_prebuilt_bundle_desktop_and_icon(self, pkgs_json):
        """.desktop и иконка генерируются; %%U не должен съесться макросом rpm."""
        import gen_specs
        m = gen_specs.Package(**self.THRONE)
        body = gen_specs.body_prebuilt(m, ["unzip"], [])
        assert "Exec=/opt/Throne/Throne %%U" in body
        assert "StartupWMClass=Throne" in body
        assert "Categories=Network;" in body
        assert ("install -Dm0644 \"$TMPD/Throne/Throne.png\" "
                "%{buildroot}%{_datadir}/icons/hicolor/256x256/apps/%{name}.png") in body
        assert "%{_datadir}/applications/%{name}.desktop" in body.split("%files")[1]

    def test_prebuilt_bundle_suppresses_bundled_provides(self, pkgs_json):
        """Свой Qt внутри бандла не должен попадать в Provides/Requires пакета."""
        import gen_specs
        m = gen_specs.Package(**self.THRONE)
        spec = gen_specs.render("Throne", "1.4.6", {"Throne": m})
        assert "%global __provides_exclude_from ^/opt/Throne/.*$" in spec
        assert "%global __requires_exclude_from ^/opt/Throne/.*$" in spec
        assert "Source0:        Throne-%{version}-linux-amd64.zip" in spec
        assert "Source1:        Throne-%{version}-linux-arm64.zip" in spec

    def test_prebuilt_single_binary_mode_unchanged(self, pkgs_json):
        """Без bundle поведение прежнее: один бинарь плюс LICENSE из архива."""
        import gen_specs
        p = {"name": "linuxwave", "eco": "prebuilt", "host": "github",
             "slug": "orhun/linuxwave", "ver": "0.4.0", "tagp": "v",
             "topdir": "%{name}-%{version}", "bins": ["linuxwave"],
             "assets": {"x86_64": "linuxwave-%{version}-x86_64-linux.tar.gz"},
             "man1": True}
        body = gen_specs.body_prebuilt(gen_specs.Package(**p), [], [])
        assert 'tar -xzf "$T" -C "$TMPD"' in body
        assert 'install -Dm0755 "$TMPD/%{name}-%{version}/%{name}"' in body
        assert "%{_licensedir}/%{name}" in body
        assert "/opt/" not in body

    def test_prebuilt_header_two_sources_only(self, pkgs_json):
        """prebuilt-спека: Source0/1 = оба ассета, никакого source-тарбола"""
        import gen_specs
        p = {"name": "linuxwave", "eco": "prebuilt", "host": "github",
             "slug": "orhun/linuxwave", "ver": "0.4.0", "tagp": "v",
             "topdir": "%{name}-%{version}", "bins": ["linuxwave"],
             "assets": {"x86_64": "linuxwave-%{version}-x86_64-linux.tar.gz",
                        "aarch64": "linuxwave-%{version}-aarch64-linux.tar.gz"},
             "man1": True}
        m = gen_specs.Package(**p)
        spec = gen_specs.render("linuxwave", "0.4.0", {"linuxwave": m})
        assert "Source0:        linuxwave-%{version}-x86_64-linux.tar.gz" in spec
        assert "Source1:        linuxwave-%{version}-aarch64-linux.tar.gz" in spec
        assert "Source0:        %{name}-%{version}.tar.gz" not in spec
        assert "BuildRequires" not in spec
        assert "zig" not in spec

    def test_suse_name_map(self):
        """Fedora-имена BR переводятся в openSUSE (Tumbleweed: python3 => 3.13)"""
        import gen_specs
        cases = {
            "cargo-rpm-macros": "cargo-packaging",
            "python3-dbus": "python313-dbus-python",
            "python3-distro": "python313-distro",
            "python3-netifaces": "python313-netifaces",
            "python3-setproctitle": "python313-setproctitle",
            "python3-colorama": "python313-colorama",
            "python3-rich": "python313-rich",
            "libusb1-devel": "libusb-1_0-devel",
            "libjpeg-turbo-devel": "libjpeg8-devel",
            "glslang": "glslang-devel",
            "python3-devel": "python313-devel",
            "python3": "python313",
            "golang": "go",
        }
        for fedora, suse_name in cases.items():
            assert gen_specs.suse(fedora) == suse_name, \
                f"suse({fedora!r}) = {gen_specs.suse(fedora)!r}, ожидалось {suse_name!r}"

    def test_suse_name_map_contains_legacy(self):
        """Не должно остаться Fedora-имён в pkgs.json, непереведённых сuse()"""
        import json, os, gen_specs
        pkgs = json.load(open(os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "pkgs.json")))
        fedora_only = {"python3-dbus", "libjpeg-turbo-devel", "libusb1-devel"}
        for pkg in pkgs["packages"]:
            for br in pkg.get("br", []):
                base = br.split()[0] if br.split() else br
                assert base not in fedora_only or gen_specs.suse(base) != base, \
                    f"{pkg['name']}: BR {base!r} не переведён для openSUSE"

    def test_licence_british_spelling_packaged(self):
        """license_file="LICENCE" (UK) упаковывается: glob LICEN[CS]E* + %license-запись"""
        import gen_specs
        p = {"name": "tailspin", "eco": "cargo", "host": "github",
             "slug": "bensadeh/tailspin", "ver": "7.0.0", "tagp": "",
             "topdir": "tailspin-7.0.0", "bins": ["tspin"],
             "license_file": "LICENCE"}
        m = gen_specs.Package(**p)
        spec = gen_specs.render("tailspin", "7.0.0", {"tailspin": m})
        assert "for f in LICEN[CS]E* COPYING*" in spec, \
            "loop не матчил файл LICENCE (UK-написание)"
        assert "%license %{_licensedir}/%{name}/LICENCE" in spec, \
            "нет %license-записи %{_licensedir}/%{name}/LICENCE"
        assert "target/release/tspin" in spec, "нет установки target/release/tspin"

    def test_topdir_persisted(self, pkgs_json):
        """Все enabled-пакеты имеют topdir (идемпотентность --all)"""
        missing = [p["name"] for p in pkgs_json["packages"]
                   if p.get("enabled", True) and not p.get("topdir")]
        assert not missing, f"Нет topdir у: {missing}"

    def test_license_file_cargo_single(self, sample_pkg):
        """license_file на cargo-пакете даёт явный %license без дублей/каталога"""
        import gen_specs
        m = gen_specs.Package(**{**sample_pkg, "license_file": "LICENSE"})
        spec = gen_specs.render(m.name, m.ver or "1.0.0", {m.name: m})
        lines = spec.splitlines()
        files_block = lines[lines.index("%files"):lines.index("%changelog")]
        assert "%license %{_licensedir}/%{name}/LICENSE" in files_block
        assert "%{_licensedir}/%{name}" not in [
            ln for ln in files_block if not ln.startswith("%license ")], \
            "перекрывающийся каталог не должен оставаться в %files"
        assert files_block.count("%license %{_licensedir}/%{name}/LICENSE") == 1

    def test_license_files_array(self, sample_pkg):
        """license_files = [MIT, Apache]: обе записи %license, порядок сохранён"""
        import gen_specs
        m = gen_specs.Package(**{**sample_pkg,
                                 "license_files": ["LICENSE-MIT", "LICENSE-APACHE"]})
        spec = gen_specs.render(m.name, "1.0.0", {m.name: m})
        lines = spec.splitlines()
        files_block = lines[lines.index("%files"):lines.index("%changelog")]
        assert ("%license %{_licensedir}/%{name}/LICENSE-MIT\n"
                "%license %{_licensedir}/%{name}/LICENSE-APACHE") == \
            "\n".join(l for l in files_block if l.startswith("%license %{_licensedir}"))
        assert "%{_licensedir}/%{name}" not in [
            ln for ln in files_block if ln.startswith("%{_licensedir}")], \
            "не должно оставаться перекрывающихся записей каталога"
        assert sum(l.startswith("%license") for l in files_block) == 2
        # body_cargo остаётся без Fedora-макросов
        assert "cargo build --release --offline" in spec

    def test_out_flag_writes_valid_spec_atomically(self, pkgs_json, tmp_path,
                                                   monkeypatch, capsys):
        """Bug A: reconcile писал spec в stdout, а не в SPECS/<name>.spec.

        state обновлялся, спека оставалась прежней -> regen_gate валился на
        idempotency. CLI обязан писать файл, а spec — не утекать в stdout.
        """
        import gen_specs, re
        # Имя берём из каталога, а не прибиваем гвоздями: пакеты приходят и
        # уходят (например, выбывают, когда их начинает поставлять сам
        # дистрибутив), и тест не должен от этого краснеть.
        name = sample_go_package(pkgs_json)
        out = tmp_path / "SPECS" / f"{name}.spec"
        monkeypatch.setattr(sys, "argv",
                            ["gen_specs.py", name, "9.9.9", "--out", str(out)])
        gen_specs.main()
        captured = capsys.readouterr()
        spec = out.read_text()
        assert re.search(rf"^Name:\s+{re.escape(name)}\s*$", spec, re.MULTILINE)
        assert re.search(r"^Version:\s+9\.9\.9\s*$", spec, re.MULTILINE)
        assert "%changelog" in spec
        assert captured.out.strip() == "", "spec не должен утекать в stdout"
        assert not (out.with_name(out.name + ".tmp")).exists(), "остался .tmp"

    def test_out_matches_render(self, tmp_path):
        """--out пишет ровно то, что отдал бы render()."""
        import gen_specs, json
        from pathlib import Path
        pkgs = gen_specs.load_pkgs(Path(ROOT) / "pkgs.json")
        meta = gen_specs.make_meta(pkgs)
        name = sample_go_package(json.loads(
            (Path(ROOT) / "pkgs.json").read_text()))
        out = tmp_path / f"{name}.spec"
        gen_specs.write_spec_atomic(name, "1.2.3", meta, out)
        assert out.read_text() == gen_specs.render(name, "1.2.3", meta)

    def test_validate_rejects_bad_specs(self):
        import gen_specs
        for bad in ("", "   \n", "garbage\n", "Name: duf\nVersion: 1.0\n",
                    "Name: other\nVersion: 1.0\n%changelog\n"):
            with pytest.raises(ValueError):
                gen_specs.validate_spec(bad, "duf", "1.0")

    def test_atomic_write_keeps_old_file_on_invalid_render(self, tmp_path,
                                                           monkeypatch):
        """Провал генерации НЕ перезаписывает боевую спеку и не оставляет .tmp."""
        import gen_specs
        from pathlib import Path
        meta = gen_specs.make_meta(
            gen_specs.load_pkgs(Path(ROOT) / "pkgs.json"))
        out = tmp_path / "duf.spec"
        out.write_text("OLD-SPEC\n")
        monkeypatch.setattr(gen_specs, "render", lambda *a, **k: "")
        with pytest.raises(ValueError):
            gen_specs.write_spec_atomic("duf", "1.2.3", meta, out)
        assert out.read_text() == "OLD-SPEC\n"
        assert not (out.with_name(out.name + ".tmp")).exists()

    def test_license_files_autoextract_to_files(self, sample_pkg):
        """Тело без %license (c-make) получает список записей после %files"""
        import gen_specs
        p = {**{k: v for k, v in sample_pkg.items()}, "eco": "c-make",
             "bins": [], "install_cmd": "install -Dpm0755 foo %{buildroot}%{_bindir}/foo"}
        p["bins"] = ["foo"]
        m = gen_specs.Package(**{**p, "license_files": ["LICENSE", "COPYING"]})
        spec = gen_specs.render(m.name, "1.0.0", {m.name: m})
        lines = spec.splitlines()
        fi = lines.index("%files")
        lic = [ln for ln in lines[fi:] if ln.startswith("%license ")]
        assert len(lic) == 2
        assert lic[0] == "%license %{_licensedir}/%{name}/LICENSE"


class TestGoBuildOutput:
    """go build -o <имя> при существующем каталоге <имя> кладёт бинарь внутрь.

    В candy-rpm так упал dive (сборки 11390032 и 11399379, все 8 chroot'ов):
    в корне wagoodman/dive есть каталог dive, и %install получал каталог
    вместо файла — "install: omitting directory 'dive'". Здесь dive выключен,
    но генератор тот же, поэтому ловушку закрываем и проверяем на обоих
    репозиториях одинаково.
    """

    @staticmethod
    def _spec(name):
        import subprocess
        return subprocess.run(
            [sys.executable, os.path.join(ROOT, "bin/gen_specs.py"), name, "1.0.0"],
            capture_output=True, text=True, check=True).stdout

    def test_binary_is_built_into_a_separate_directory(self, pkgs_json):
        name = sample_go_package(pkgs_json)
        spec = self._spec(name)
        assert "mkdir -p .candy-out" in spec
        assert f"-o .candy-out/{name} " in spec

    def test_install_reads_the_built_binary_not_the_upstream_path(self, pkgs_json):
        name = sample_go_package(pkgs_json)
        spec = self._spec(name)
        assert f"install -Dpm0755 .candy-out/{name} " in spec
        assert f"install -Dpm0755 {name} %{{buildroot}}" not in spec


class TestPrebuiltSingleBinary:
    """prebuilt без bundle: статический бинарь из релиза (lnav)."""

    LNAV = {
        "name": "lnav", "eco": "prebuilt", "host": "github", "slug": "tstack/lnav",
        "license": "BSD-2-Clause", "summary": "просмотр логов", "bins": ["lnav"],
        "br": ["unzip"], "topdir": "lnav-%{version}",
        "man1": True, "man_path": "lnav.1", "license_in_archive": False,
        "assets": {"x86_64": "lnav-%{version}-linux-musl-x86_64.zip",
                   "aarch64": "lnav-%{version}-linux-musl-arm64.zip"},
    }

    def _spec(self, extra=None):
        import gen_specs
        p = dict(self.LNAV)
        if extra:
            p.update(extra)
        return gen_specs.render("lnav", "0.14.1", {"lnav": gen_specs.Package(**p)})

    def test_man_page_from_archive_root(self):
        """man лежит рядом с бинарём, а не в man/ — путь задаётся man_path."""
        s = self._spec()
        assert 'install -Dm0644 "$TMPD/lnav-%{version}/lnav.1" %{buildroot}%{_mandir}/man1/%{name}.1' in s
        assert "%{_mandir}/man1/%{name}.1*" in s

    def test_no_license_when_archive_has_none(self):
        """Апстрим не кладёт лицензию в musl-архив: %license не должен ссылаться в пустоту."""
        s = self._spec()
        files = s[s.index("\n%files"):]
        assert "%license" not in files
        assert "%{_licensedir}" not in files
        assert "install -Dm0644 \"$TMPD/lnav-%{version}/LICENSE\"" not in s

    def test_license_still_installed_when_present(self):
        """Регрессия: пакетам с лицензией в архиве ничего не сломали."""
        s = self._spec({"license_in_archive": True})
        assert 'install -Dm0644 "$TMPD/lnav-%{version}/LICENSE"' in s
        assert "%{_licensedir}/%{name}" in s[s.index("\n%files"):]

    def test_zip_unpacked_not_tar(self):
        s = self._spec()
        assert 'unzip -qq "$T" -d "$TMPD"' in s
        assert "tar -xzf" not in s


class TestCargoIgnoreMsrv:
    """ignore_msrv: апстрим требует rustc новее, чем есть в дистрибутиве."""

    def _spec(self, **kw):
        import gen_specs
        p = {"name": "tabiew", "eco": "cargo", "host": "github",
             "slug": "shshemi/tabiew", "bins": ["tw"]}
        p.update(kw)
        return gen_specs.render("tabiew", "0.16.0", {"tabiew": gen_specs.Package(**p)})

    def test_flag_added_when_requested(self):
        assert "cargo build --release --offline --ignore-rust-version" in self._spec(ignore_msrv=True)

    def test_flag_absent_by_default(self):
        s = self._spec()
        assert "cargo build --release --offline" in s
        assert "--ignore-rust-version" not in s


# Последний Throne, опубликованный под старым именем:
#   arcticlore/candy-opensuse  сборка 11647619  1.5.1-1
LAST_SHIPPED_THRONE = "1.5.1-1"


def _evr_key(evr):
    import re
    ver, _, rel = evr.partition("-")
    def parts(s):
        return [int(x) if x.isdigit() else x
                for x in re.findall(r"\d+|[A-Za-z]+", s)]
    return (parts(ver), parts(rel))


def test_throne_obsoletes_covers_installed_throne():
    """Obsoletes обязан перекрывать последний опубликованный Throne.

    Проверяем самый опасный случай: апстрим выпускает ровно ту же
    версию, что последней выходила под старым именем.  Тогда
    'Obsoletes: Throne < %{version}-%{release}' при release=1 даёт
    'Throne < 1.5.1-1' и НЕ покрывает установленный Throne-1.5.1-1:
    апгрейда не будет, а ручная установка упрётся в конфликт файлов
    по /opt/Throne и %{_bindir}/Throne.  Спасает поднятый release.

    Версию берём не из SPECS/throne.spec — там намеренно заглушка
    Version: 0, потому что throne ещё не в state.json и волна
    подставит апстрим-версию сама.
    """
    import re
    from pathlib import Path
    import gen_specs
    pf = gen_specs.load_pkgs(Path(ROOT) / "pkgs.json")
    meta = {p.name: p for p in pf.packages}
    ver = LAST_SHIPPED_THRONE.split("-")[0]
    spec = gen_specs.render("throne", ver, meta)
    rel = re.search(r"^Release:\s*(\S+)", spec, re.M).group(1).replace("%{?dist}", "")
    new = f"{ver}-{rel}"
    assert _evr_key(new) > _evr_key(LAST_SHIPPED_THRONE), (
        f"throne {new} не перекрывает опубликованный Throne "
        f"{LAST_SHIPPED_THRONE}: 'Obsoletes: Throne < {new}' не сработает"
    )