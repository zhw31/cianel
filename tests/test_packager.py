"""Tests for unified Typst package staging and safe junction cleanup."""

from __future__ import annotations

from pathlib import Path

from cianel.engine.packager import list_staged_packages, stage_packages
from cianel.models import TypstPackageMount


def _make_pkg(base: Path, ns: str, name: str, ver: str, body: str) -> Path:
    d = base / ns / name / ver
    d.mkdir(parents=True, exist_ok=True)
    (d / "typst.toml").write_text(
        f'[package]\nname = "{name}"\nversion = "{ver}"\nentrypoint = "lib.typ"\n',
        encoding="utf-8",
    )
    (d / "lib.typ").write_text(body, encoding="utf-8")
    return d


def test_stage_packages_priority_and_safe_cleanup(tmp_path: Path) -> None:
    root = tmp_path / "site"
    cache = root / ".cianel-cache"
    plugin_pkg_root = tmp_path / "plugin_pkgs"
    p_mount = _make_pkg(plugin_pkg_root, "cianel-plugin", "demo", "0.1.0", '#let x = "plugin"')
    _make_pkg(root / "packages", "local", "foo", "0.1.0", '#let v = "project"')
    _make_pkg(cache / "fetched-packages", "local", "foo", "0.1.0", '#let v = "fetched"')

    stage = stage_packages(
        root=root,
        cache_dir=cache,
        plugin_mounts=[TypstPackageMount("cianel-plugin", "demo", "0.1.0", p_mount)],
        include_os_local=False,
    )
    pkgs = list_staged_packages(stage)
    assert "@cianel/core:0.1.0" in pkgs
    assert "@cianel/compat:0.1.0" in pkgs
    assert "@cianel-plugin/demo:0.1.0" in pkgs
    assert "@local/foo:0.1.0" in pkgs

    # Project package must override fetched package
    staged_lib = (stage / "local" / "foo" / "0.1.0" / "lib.typ").read_text(encoding="utf-8")
    assert '"project"' in staged_lib

    # Re-staging with identical inputs hits .stage-manifest.json fast path
    manifest = stage / ".stage-manifest.json"
    assert manifest.is_file()
    mtime_before = manifest.stat().st_mtime_ns
    stage_packages(
        root=root,
        cache_dir=cache,
        plugin_mounts=[TypstPackageMount("cianel-plugin", "demo", "0.1.0", p_mount)],
        include_os_local=False,
    )
    assert manifest.stat().st_mtime_ns == mtime_before

    # Re-staging must remove stale plugin mount and NOT delete original plugin or project source files
    stage_packages(root=root, cache_dir=cache, plugin_mounts=[], include_os_local=False)
    assert "@cianel-plugin/demo:0.1.0" not in list_staged_packages(stage)
    assert (p_mount / "lib.typ").is_file()
    assert (root / "packages" / "local" / "foo" / "0.1.0" / "lib.typ").is_file()
