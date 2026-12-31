"""Tests for unified doc, standalone page, recursive folders, SVG slides, opt-in web PDF, license, and selective publish."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from cianel.cli import main as cli_main
from cianel.engine.builder import SiteBuilder
from cianel.engine.publisher import publish_paths


def test_unified_doc_tree_citation_license_and_no_web_pdf(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text(
        '[site]\ntitle = "Notes"\nauthor = "Tester"\nurl = "https://example.org"\n'
        '[license]\nenabled = true\nname = "CC BY-NC-SA 4.0"\n'
        'url = "https://creativecommons.org/licenses/by-nc-sa/4.0/"\n',
        encoding="utf-8",
    )
    folder = tmp_path / "content" / "course"
    folder.mkdir(parents=True)
    (folder / "_meta.toml").write_text('title = "Systems Course"\n', encoding="utf-8")
    (folder / "01-intro.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Intro", date: "2026-12-01", order: 1, '
        'authors: ("Alice",), venue: "OSDI 2026", tags: ("sys/os",))\n'
        '= Start\nHello world.\n',
        encoding="utf-8",
    )
    (folder / "02-optout.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "OptOut", date: "2026-12-02", order: 2, license: false)\n'
        '= End\nNo license block here.\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build()
    assert not stats.errors
    html_01 = (tmp_path / "_site" / "course" / "01-intro" / "index.html").read_text(encoding="utf-8")
    assert "Systems Course" in html_01
    assert "OSDI 2026" in html_01
    assert "CC BY-NC-SA 4.0" in html_01
    assert "↓ PDF" not in html_01
    assert list((tmp_path / "_site").rglob("*.pdf")) == []

    html_02 = (tmp_path / "_site" / "course" / "02-optout" / "index.html").read_text(encoding="utf-8")
    assert 'class="tl-license"' not in html_02


def test_standalone_page_and_recursive_folder_structure(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text(
        '[site]\ntitle = "DocsSite"\nurl = "https://example.org"\n',
        encoding="utf-8",
    )
    c = tmp_path / "content"
    (c / "guides" / "basics").mkdir(parents=True)
    (c / "guides" / "advanced").mkdir(parents=True)

    (c / "about.typ").write_text(
        '#import "@cianel/core:0.1.0": page\n'
        '#show: page.with(title: "About Me", date: "2026-12-30", license: false)\n'
        'Standalone custom page.\n',
        encoding="utf-8",
    )
    (c / "guides" / "_meta.toml").write_text('title = "Guides"\ntree_root = true\ndescription = "All guides"\n', encoding="utf-8")
    (c / "guides" / "index.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Guides Overview", date: "2026-12-01")\n'
        'Welcome to the guides.\n',
        encoding="utf-8",
    )
    (c / "guides" / "basics" / "_meta.toml").write_text('title = "Basics"\norder = 1\n', encoding="utf-8")
    (c / "guides" / "basics" / "01-start.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Start Here", date: "2026-12-02", order: 1)\n'
        'First step.\n',
        encoding="utf-8",
    )
    (c / "guides" / "advanced" / "_meta.toml").write_text('title = "Advanced"\norder = 2\n', encoding="utf-8")
    (c / "guides" / "advanced" / "02-deep.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Deep Dive", date: "2026-12-03", order: 1)\n'
        'Second step.\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build()
    assert not stats.errors

    # Standalone page exists, excluded from archive & RSS
    assert (tmp_path / "_site" / "about" / "index.html").is_file()
    archive_html = (tmp_path / "_site" / "archive" / "index.html").read_text(encoding="utf-8")
    rss_xml = (tmp_path / "_site" / "rss.xml").read_text(encoding="utf-8")
    assert "About Me" not in archive_html
    assert "About Me" not in rss_xml

    # Custom index.typ renders recursive folder_children
    guides_html = (tmp_path / "_site" / "guides" / "index.html").read_text(encoding="utf-8")
    assert "Basics" in guides_html and "Start Here" in guides_html and "Deep Dive" in guides_html

    # Auto-generated subfolder landing pages exist
    sub_html = (tmp_path / "_site" / "guides" / "basics" / "index.html").read_text(encoding="utf-8")
    assert "Start Here" in sub_html and "Guides" in sub_html

    # Breadcrumbs & cross-subfolder DFS prev/next
    start_html = (tmp_path / "_site" / "guides" / "basics" / "01-start" / "index.html").read_text(encoding="utf-8")
    assert "tl-breadcrumbs" in start_html
    assert "Guides Overview" in start_html  # prev page across folder boundary
    assert "Deep Dive" in start_html        # next page across subfolder boundary
    assert "tl-back-to-top" in start_html
    assert "tl-logo-seal" in start_html


def test_svg_slide_deck_and_opt_in_pdf(tmp_path: Path) -> None:
    from cianel.cli import build_parser

    (tmp_path / "site.toml").write_text('[site]\ntitle = "SlidesSite"\n', encoding="utf-8")
    sdir = tmp_path / "content" / "talks"
    sdir.mkdir(parents=True)
    slide_src = sdir / "demo.typ"
    slide_src.write_text(
        '#import "@cianel/core:0.1.0": slide-meta\n'
        '#slide-meta(title: "Demo Talk", date: "2026-12-30", event: "Meetup", tags: ("slides",))\n'
        '#set page(paper: "presentation-16-9", margin: 1.5cm)\n'
        '= Slide One\nHello SVG deck.\n'
        '#pagebreak()\n'
        '= Slide Two\nSecond page.\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build()
    assert not stats.errors
    assert stats.slide_svg_compiled == 1
    assert stats.pdf_compiled == 0

    out_dir = tmp_path / "_site" / "talks" / "demo"
    assert (out_dir / "slide-1.svg").is_file()
    assert (out_dir / "slide-2.svg").is_file()
    assert list((tmp_path / "_site").rglob("*.pdf")) == []

    slide_html = (out_dir / "index.html").read_text(encoding="utf-8")
    assert "data-slide-deck" in slide_html
    assert "slide-1.svg" in slide_html and "slide-2.svg" in slide_html
    assert "↓ PDF" not in slide_html

    # Warm build hits cache for SVG slide with 0 recompiles
    stats_warm = SiteBuilder(tmp_path).build()
    assert not stats_warm.errors
    assert stats_warm.cache_hits == 1
    assert stats_warm.compiled == 0

    # Opt-in `pdf: true` emits downloadable PDF beside index.html and shows ↓ PDF button
    slide_src.write_text(
        '#import "@cianel/core:0.1.0": slide-meta\n'
        '#slide-meta(title: "Demo Talk", date: "2026-12-30", event: "Meetup", tags: ("slides",), pdf: true)\n'
        '#set page(paper: "presentation-16-9", margin: 1.5cm)\n'
        '= Slide One\nHello SVG deck.\n'
        '#pagebreak()\n'
        '= Slide Two\nSecond page.\n',
        encoding="utf-8",
    )
    stats_pdf = SiteBuilder(tmp_path).build()
    assert not stats_pdf.errors
    assert stats_pdf.pdf_compiled == 1
    out_pdf = out_dir / "demo.pdf"
    assert out_pdf.is_file() and out_pdf.read_bytes().startswith(b"%PDF-")
    assert "↓ PDF" in (out_dir / "index.html").read_text(encoding="utf-8")

    # Standalone `cianel pdf` CLI subcommand has been removed
    subparsers_action = next(a for a in build_parser()._actions if getattr(a, "choices", None))
    assert "pdf" not in subparsers_action.choices


def test_custom_content_type_via_plugin_and_toml(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text(
        '[site]\ntitle = "Custom"\n'
        '[types.digest]\ntemplate = "doc.html"\nindex_in_archive = true\n',
        encoding="utf-8",
    )
    (tmp_path / "plugins").mkdir()
    (tmp_path / "plugins" / "snippet_type.py").write_text(
        "from cianel.models import ContentTypeSpec\n"
        "from cianel.plugins.protocol import CianelPlugin\n"
        "class SnippetPlugin(CianelPlugin):\n"
        '    name = "snippet_type"\n'
        "    def register_content_types(self, ctx):\n"
        '        return [ContentTypeSpec(name="snippet", template="blank.html", index_in_archive=False)]\n'
        "plugin = SnippetPlugin()\n",
        encoding="utf-8",
    )
    content = tmp_path / "content"
    content.mkdir()
    (content / "d.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Weekly Digest", date: "2026-12-10", type: "digest")\n'
        'Digest body.\n',
        encoding="utf-8",
    )
    (content / "s.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Hidden Snippet", date: "2026-12-11", type: "snippet")\n'
        'Snippet body.\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build()
    assert not stats.errors
    assert (tmp_path / "_site" / "d" / "index.html").is_file()
    assert (tmp_path / "_site" / "s" / "index.html").is_file()
    arc = (tmp_path / "_site" / "archive" / "index.html").read_text(encoding="utf-8")
    assert "Weekly Digest" in arc
    assert "Hidden Snippet" not in arc


def test_selective_whitelist_unlisted_and_ignore(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text(
        '[site]\ntitle = "Sel"\n'
        '[publish]\ndefault_publish = false\n',
        encoding="utf-8",
    )
    (tmp_path / ".cianelignore").write_text("private/**\n", encoding="utf-8")
    content = tmp_path / "content"
    (content / "private").mkdir(parents=True)
    (content / "yes.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Public", date: "2026-12-01", publish: true, tags: ("ok",))\n'
        'Visible.\n',
        encoding="utf-8",
    )
    (content / "no.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "PrivateDefault", date: "2026-12-02")\n'
        'Skipped.\n',
        encoding="utf-8",
    )
    (content / "unlisted.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "DirectOnly", date: "2026-12-03", publish: true, unlisted: true, tags: ("secret",))\n'
        'Direct link.\n',
        encoding="utf-8",
    )
    (content / "private" / "x.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Ignored", date: "2026-12-04", publish: true)\n'
        'Ignored.\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build()
    assert not stats.errors
    assert (tmp_path / "_site" / "yes" / "index.html").is_file()
    assert (tmp_path / "_site" / "unlisted" / "index.html").is_file()
    assert not (tmp_path / "_site" / "no" / "index.html").exists()
    assert not (tmp_path / "_site" / "private" / "x" / "index.html").exists()

    arc = (tmp_path / "_site" / "archive" / "index.html").read_text(encoding="utf-8")
    assert "Public" in arc and "DirectOnly" not in arc
    idx = json.loads((tmp_path / "_site" / "search-index.json").read_text(encoding="utf-8"))
    assert [i["title"] for i in idx] == ["Public"]


def test_publish_collects_deps_and_excludes_drafts(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-b", "main", str(tmp_path)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(tmp_path), "config", "user.email", "t@example.com"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "config", "user.name", "Tester"], check=True)

    (tmp_path / "site.toml").write_text('[site]\ntitle = "Pub"\n', encoding="utf-8")
    c = tmp_path / "content"
    c.mkdir()
    (c / "data.json").write_text('{"k": "val"}', encoding="utf-8")
    (c / "article.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Ready", date: "2026-12-30", draft: true)\n'
        '#let d = json("data.json")\nValue: #d.k\n',
        encoding="utf-8",
    )
    (c / "wip.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "WIP", date: "2026-12-30", draft: true)\n'
        'Unfinished.\n',
        encoding="utf-8",
    )

    dry = publish_paths(tmp_path, ["content/article.typ"], mark_published=True, dry_run=True)
    assert dry["ok"] is True
    assert "content/article.typ" in dry["files"]
    assert "content/data.json" in dry["files"]
    assert "content/wip.typ" not in dry["files"]


def test_auto_site_url_feeds_and_inline_theme_css(tmp_path: Path, monkeypatch) -> None:
    import xml.etree.ElementTree as ET
    from cianel.config import load_config

    # 1. GITHUB_REPOSITORY auto-detection
    monkeypatch.setenv("GITHUB_REPOSITORY", "alice/notes")
    (tmp_path / "site.toml").write_text('[site]\ntitle = "Alice"\nurl = "auto"\n', encoding="utf-8")
    assert load_config(tmp_path)["site"]["url"] == "https://alice.github.io/notes"

    monkeypatch.setenv("GITHUB_REPOSITORY", "alice/alice.github.io")
    assert load_config(tmp_path)["site"]["url"] == "https://alice.github.io"

    # 2. CNAME beats GITHUB_REPOSITORY
    (tmp_path / "CNAME").write_text("blog.alice.dev\n", encoding="utf-8")
    assert load_config(tmp_path)["site"]["url"] == "https://blog.alice.dev"

    # 3. CLI/env override beats CNAME
    assert load_config(tmp_path, site_url_override="https://override.example") ["site"]["url"] == "https://override.example"
    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)
    (tmp_path / "CNAME").unlink()

    # 4. Full RSS 2.0 / Atom / filters / inline theme CSS / tag_slug
    (tmp_path / "site.toml").write_text(
        '[site]\ntitle = "FeedTest"\nauthor = "Alice"\ndescription = "Notes"\nurl = "https://alice.dev"\nlang = "en"\n'
        '[feeds]\nenabled = true\nrss = true\natom = true\nsitemap = true\nrobots = true\n'
        'limit = 0\nfull_content = true\nexclude_tags = ["SkipMe"]\nexclude_paths = ["internal/**"]\n'
        '[theme.colors.light]\naccent = "oklch(50% 0.15 20)"\n'
        '[theme.colors.dark]\naccent = "oklch(75% 0.12 60)"\n'
        '[theme.layout]\ncontent_max_width = "50rem"\n',
        encoding="utf-8",
    )
    c = tmp_path / "content"
    (c / "internal").mkdir(parents=True)
    (c / "keep.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Keep Post", date: "2026-12-20", tags: ("Sys/OS",))\n'
        'Body text with fallback excerpt for RSS.\n',
        encoding="utf-8",
    )
    (c / "skip-tag.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Skip Tag", date: "2026-12-21", tags: ("SkipMe",))\n'
        'Hidden from feed.\n',
        encoding="utf-8",
    )
    (c / "internal" / "skip-path.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Skip Path", date: "2026-12-22", tags: ("Public",))\n'
        'Hidden by exclude_paths.\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build()
    assert not stats.errors, stats.errors

    rss_raw = (tmp_path / "_site" / "rss.xml").read_text(encoding="utf-8")
    root_el = ET.fromstring(rss_raw)
    items = root_el.findall("./channel/item")
    assert len(items) == 1
    assert items[0].findtext("title") == "Keep Post"
    assert items[0].findtext("pubDate") is not None
    assert items[0].findtext("category") == "Sys/OS"
    assert "fallback excerpt" in (items[0].findtext("description") or "")
    assert "content:encoded" in rss_raw
    assert 'rel="self"' in rss_raw

    atom_raw = (tmp_path / "_site" / "atom.xml").read_text(encoding="utf-8")
    ET.fromstring(atom_raw)
    assert "Keep Post" in atom_raw and "Skip Tag" not in atom_raw and "Skip Path" not in atom_raw

    page_html = (tmp_path / "_site" / "keep" / "index.html").read_text(encoding="utf-8")
    assert 'id="cianel-config-theme"' in page_html
    assert "--color-accent:oklch(50% 0.15 20)" in page_html
    assert "--content-max-width:50rem" in page_html
    assert '/tags/sys/os/' in page_html

    assert (tmp_path / "_site" / "assets" / "favicon.svg").is_file()
    assert 'href="/assets/favicon.svg"' in page_html
    assert "tl-logo-seal" in page_html
    assert "tl-back-to-top" in page_html
    assert "#2abc89" not in page_html

    # Disable Atom and verify clean omission
    (tmp_path / "site.toml").write_text(
        '[site]\ntitle = "FeedTest"\nurl = "https://alice.dev"\n'
        '[feeds]\nenabled = true\nrss = false\natom = false\nsitemap = true\nrobots = true\n',
        encoding="utf-8",
    )
    stats2 = SiteBuilder(tmp_path).build(clean=True)
    assert not stats2.errors
    assert not (tmp_path / "_site" / "rss.xml").exists()
    assert not (tmp_path / "_site" / "atom.xml").exists()
    assert (tmp_path / "_site" / "sitemap.xml").is_file()

