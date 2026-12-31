"""Release-readiness tests covering version lockstep, Typst Universe checks, and @preview integration."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

from cianel.engine.builder import SiteBuilder

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_prepare_release() -> ModuleType:
    """Import scripts/prepare_release.py directly without turning scripts/ into a package."""
    script_path = REPO_ROOT / "scripts" / "prepare_release.py"
    spec = importlib.util.spec_from_file_location("prepare_release", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_version_lockstep_and_typst_package_sync() -> None:
    rel = _load_prepare_release()

    lockstep_results = rel.check_version_lockstep(REPO_ROOT)
    lockstep_failures = [r for r in lockstep_results if not r.ok]
    assert not lockstep_failures, lockstep_failures

    pkg_results = rel.validate_typst_package(REPO_ROOT, require_thumbnail=False, compile_check=False)
    pkg_failures = [r for r in pkg_results if not r.ok]
    assert not pkg_failures, pkg_failures

    bad_tag_results = rel.check_version_lockstep(REPO_ROOT, tag="vv0.1.0")
    bad_tag_by_name = {r.name: r for r in bad_tag_results}
    assert "version.git_tag" in bad_tag_by_name
    assert not bad_tag_by_name["version.git_tag"].ok

    manifest = rel.read_toml(REPO_ROOT / "typst-package" / "typst.toml")
    assert manifest["package"]["license"] == "MIT-0"
    license_text = (REPO_ROOT / "typst-package" / "LICENSE").read_text(encoding="utf-8")
    assert "MIT No Attribution" in license_text or "Permission is hereby granted, free of charge" in license_text

    thumbnail = REPO_ROOT / "typst-package" / "thumbnail.png"
    if thumbnail.is_file():
        width, height, size_bytes = rel.validate_thumbnail(thumbnail)
        assert max(width, height) >= 1080
        assert size_bytes <= 3 * 1024 * 1024


def test_universe_package_compiles_paged_html_and_cianel_site(tmp_path: Path, monkeypatch) -> None:
    rel = _load_prepare_release()
    version = rel.read_project_version(REPO_ROOT)
    assert version == "0.1.0"

    # 1 & 2. Paged PDF (no warnings) and HTML (--features html with cianel-meta) checks.
    compile_results = rel.compile_typst_package_checks(REPO_ROOT / "typst-package", version)
    compile_failures = [r for r in compile_results if not r.ok]
    assert not compile_failures, compile_failures
    assert {r.name for r in compile_results} == {"typst.compile_pdf", "typst.compile_html"}

    # 3. Full synthetic Cianel site importing @preview/cianel:0.1.0 via TYPST_PACKAGE_CACHE_PATH.
    pkg_cache = tmp_path / "pkg_cache"
    rel.stage_preview_package(
        REPO_ROOT / "typst-package",
        pkg_cache,
        version,
        include_thumbnail=True,
        require_all=False,
    )
    monkeypatch.setenv("TYPST_PACKAGE_CACHE_PATH", str(pkg_cache))
    site_root = tmp_path / "site"
    content_dir = site_root / "content"
    content_dir.mkdir(parents=True)

    (site_root / "site.toml").write_text(
        '[site]\ntitle = "Release Readiness Site"\nurl = "https://example.org"\n',
        encoding="utf-8",
    )
    (content_dir / "note.typ").write_text(
        '#import "@preview/cianel:0.1.0": doc, marginnote, callout, proof, hr, compat-frame\n'
        '#show: doc.with(title: "Preview Note", date: "2026-12-31", tags: ("Release",), pdf: true)\n\n'
        "Mean value: $overline(x)$.\n\n"
        "#marginnote[Side note content.]\n\n"
        '#callout(title: "Note", type: "note")[Callout body.]\n\n'
        '#proof(title: "Show derivation")[Derivation body.]\n\n'
        "#hr()\n\n"
        "#compat-frame[\n"
        "  #rect(width: 48pt, height: 24pt, stroke: 0.75pt)[SVG]\n"
        "]\n",
        encoding="utf-8",
    )
    (content_dir / "deck.typ").write_text(
        '#import "@preview/cianel:0.1.0": slide-meta\n'
        '#slide-meta(title: "Preview Deck", date: "2026-12-31", tags: ("Talks",))\n'
        '#set page(paper: "presentation-16-9")\n\n'
        "= Slide One\n\n"
        "First slide body.\n\n"
        "#pagebreak()\n\n"
        "= Slide Two\n\n"
        "Second slide body.\n",
        encoding="utf-8",
    )

    stats = SiteBuilder(site_root).build(no_cache=True)
    assert stats.errors == [], stats.errors

    note_html = (site_root / "_site" / "note" / "index.html").read_text(encoding="utf-8")
    for token in ("cianel-overline", "tl-marginnote", "tl-callout", "tl-details", "<svg", "tl-pdf-link"):
        assert token in note_html, f"missing {token!r} in rendered note/index.html"

    assert (site_root / "_site" / "note" / "note.pdf").is_file()
    assert (site_root / "_site" / "deck" / "slide-1.svg").is_file()
