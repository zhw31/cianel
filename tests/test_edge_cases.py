"""Comprehensive real-world SSG edge-case tests covering subpath hosting, 404, orphans, XSS, Unicode, footguns, and isolation."""

from __future__ import annotations

import json
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from cianel.config import load_config, resolve_base_path
from cianel.engine.builder import SiteBuilder


def test_subpath_hosting_and_dev_reset(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text(
        '[site]\ntitle = "SubSite"\nurl = "https://alice.github.io/my-blog"\n',
        encoding="utf-8",
    )
    c = tmp_path / "content"
    (c / "talks").mkdir(parents=True)
    (c / "a.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Alpha", date: "2026-12-01", tags: ("Sys/OS",))\n'
        'Link to #link("/talks/deck/")[deck].\n',
        encoding="utf-8",
    )
    (c / "talks" / "deck.typ").write_text(
        '#import "@cianel/core:0.1.0": slide-meta\n'
        '#slide-meta(title: "Deck", date: "2026-12-02", tags: ("Talks",))\n'
        '#set page(paper: "presentation-16-9")\n= Slide 1\n',
        encoding="utf-8",
    )

    cfg = load_config(tmp_path)
    assert resolve_base_path(cfg, is_dev=False) == "/my-blog"
    assert resolve_base_path(cfg, is_dev=True) == ""

    stats = SiteBuilder(tmp_path, is_dev=False).build()
    assert not stats.errors, stats.errors

    a_html = (tmp_path / "_site" / "a" / "index.html").read_text(encoding="utf-8")
    assert 'data-base="/my-blog"' in a_html
    assert 'href="/my-blog/assets/tokens.css"' in a_html
    assert 'href="/my-blog/assets/qianmo.css"' in a_html
    assert 'src="/my-blog/assets/qianmo.js"' in a_html
    assert 'href="/my-blog/assets/favicon.svg"' in a_html
    assert 'href="/my-blog/archive/"' in a_html
    assert 'href="/my-blog/tags/sys/os/"' in a_html
    assert 'href="/my-blog/talks/deck/"' in a_html
    assert 'href="https://alice.github.io/my-blog/a/"' in a_html

    slide_html = (tmp_path / "_site" / "talks" / "deck" / "index.html").read_text(encoding="utf-8")
    assert "/my-blog/talks/deck/slide-1.svg" in slide_html

    rss = (tmp_path / "_site" / "rss.xml").read_text(encoding="utf-8")
    assert "https://alice.github.io/my-blog/a/" in rss


def test_default_404_nojekyll_seo_and_skip_link(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text('[site]\ntitle = "SEOSite"\nurl = "https://example.org"\n', encoding="utf-8")
    c = tmp_path / "content"
    c.mkdir()
    (c / "post.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Hello SEO", date: "2026-12-10", summary: "Summary text.")\nBody.\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build()
    assert not stats.errors, stats.errors
    assert (tmp_path / "_site" / "404.html").is_file()
    assert (tmp_path / "_site" / ".nojekyll").is_file()
    html = (tmp_path / "_site" / "post" / "index.html").read_text(encoding="utf-8")
    assert '<link rel="canonical" href="https://example.org/post/">' in html
    assert 'property="og:title"' in html
    assert 'property="og:type" content="article"' in html
    assert 'name="twitter:card" content="summary"' in html
    assert 'class="tl-skip-link"' in html


def test_orphan_site_files_pruned_without_clean(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text('[site]\ntitle = "Orphan"\n', encoding="utf-8")
    c = tmp_path / "content"
    c.mkdir()
    p1 = c / "keep.typ"
    p2 = c / "remove-me.typ"
    p3 = c / "to-draft.typ"
    p1.write_text('#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "Keep", date: "2026-12-01")\nHi.\n', encoding="utf-8")
    p2.write_text('#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "Remove", date: "2026-12-02")\nBye.\n', encoding="utf-8")
    p3.write_text('#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "DraftSoon", date: "2026-12-03")\nWIP.\n', encoding="utf-8")

    b = SiteBuilder(tmp_path)
    assert not b.build().errors
    assert (tmp_path / "_site" / "remove-me" / "index.html").is_file()
    assert (tmp_path / "_site" / "to-draft" / "index.html").is_file()

    p2.unlink()
    p3.write_text('#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "DraftSoon", date: "2026-12-03", draft: true)\nWIP.\n', encoding="utf-8")
    assert not b.build(clean=False).errors
    assert (tmp_path / "_site" / "keep" / "index.html").is_file()
    assert not (tmp_path / "_site" / "remove-me" / "index.html").exists()
    assert not (tmp_path / "_site" / "to-draft" / "index.html").exists()


def test_duplicate_route_and_broken_internal_link_warnings(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text('[site]\ntitle = "WarnSite"\n', encoding="utf-8")
    c = tmp_path / "content"
    c.mkdir()
    (c / "one.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "One", date: "2026-12-01", route: "/same/")\n'
        'Broken #link("/does-not-exist/")[link].\n',
        encoding="utf-8",
    )
    (c / "two.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Two", date: "2026-12-02", route: "/same/")\nOk.\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build()
    assert not stats.errors
    assert any("Duplicate route '/same/'" in w for w in stats.warnings)
    assert any("Broken internal link '/does-not-exist/'" in w for w in stats.warnings)


def test_xss_escaping_across_html_raw_css_rss_and_search(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text(
        '[site]\ntitle = "XSS"\nurl = "https://example.org"\n'
        '[theme.colors.light]\naccent = "red</STYLE><script>alert(1)</script>"\n',
        encoding="utf-8",
    )
    c = tmp_path / "content"
    c.mkdir()
    (c / "evil.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "A \\"><script>alert(1)</script>", date: "2026-12-01", '
        'summary: "<img src=x onerror=alert(1)>", tags: ("x\\\'y",))\n'
        'Safe body.\n',
        encoding="utf-8",
    )
    (c / "rawp.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "</title><script>alert(2)</script>", layout: "raw", date: "2026-12-02")\n'
        'Raw body.\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build()
    assert not stats.errors, stats.errors

    evil_html = (tmp_path / "_site" / "evil" / "index.html").read_text(encoding="utf-8")
    assert "<script>alert(1)</script>" not in evil_html
    assert "</STYLE>" not in evil_html

    raw_html = (tmp_path / "_site" / "rawp" / "index.html").read_text(encoding="utf-8")
    assert "<script>alert(2)</script>" not in raw_html

    rss_raw = (tmp_path / "_site" / "rss.xml").read_text(encoding="utf-8")
    ET.fromstring(rss_raw)
    assert "<script>alert(1)</script>" not in rss_raw

    idx = json.loads((tmp_path / "_site" / "search-index.json").read_text(encoding="utf-8"))
    assert len(idx) == 2


def test_cjk_spaces_filenames_and_string_tag_footgun(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text('[site]\ntitle = "CJK"\nurl = "https://example.org"\n', encoding="utf-8")
    sub = tmp_path / "content" / "研究 笔记"
    sub.mkdir(parents=True)
    (sub / "第一篇 笔记.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "中文空格标题", date: "2026-12-15", tags: "Solo", authors: "Alice")\n'
        '正文内容。\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build()
    assert not stats.errors, stats.errors

    rss_raw = (tmp_path / "_site" / "rss.xml").read_text(encoding="utf-8")
    root = ET.fromstring(rss_raw)
    link = root.findtext("./channel/item/link") or ""
    assert "%20" in link and " " not in link
    assert root.findtext("./channel/item/category") == "Solo"

    atom_raw = (tmp_path / "_site" / "atom.xml").read_text(encoding="utf-8")
    ET.fromstring(atom_raw)
    sm_raw = (tmp_path / "_site" / "sitemap.xml").read_text(encoding="utf-8")
    ET.fromstring(sm_raw)


def test_empty_site_and_undated_malformed_date_posts(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text('[site]\ntitle = "Empty"\n', encoding="utf-8")
    (tmp_path / "content").mkdir()
    stats = SiteBuilder(tmp_path).build()
    assert not stats.errors, stats.errors
    assert (tmp_path / "_site" / "index.html").is_file()
    assert (tmp_path / "_site" / "archive" / "index.html").is_file()
    assert (tmp_path / "_site" / "404.html").is_file()

    (tmp_path / "content" / "undated.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "NoDate")\nHello.\n',
        encoding="utf-8",
    )
    (tmp_path / "content" / "baddate.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "BadDate", date: "not-a-date")\nHi.\n',
        encoding="utf-8",
    )
    stats2 = SiteBuilder(tmp_path).build()
    assert not stats2.errors, stats2.errors
    ET.fromstring((tmp_path / "_site" / "rss.xml").read_text(encoding="utf-8"))


def test_five_level_nesting_and_intermediate_empty_folders(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text('[site]\ntitle = "Deep"\n', encoding="utf-8")
    leaf = tmp_path / "content" / "a" / "b" / "c" / "d" / "e"
    leaf.mkdir(parents=True)
    (tmp_path / "content" / "a" / "b" / "_meta.toml").write_text('title = "Root B"\ntree_root = true\n', encoding="utf-8")
    (leaf / "01.typ").write_text('#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "Leaf 1", order: 1)\nL1.\n', encoding="utf-8")
    (leaf / "02.typ").write_text('#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "Leaf 2", order: 2)\nL2.\n', encoding="utf-8")

    stats = SiteBuilder(tmp_path).build()
    assert not stats.errors, stats.errors
    assert (tmp_path / "_site" / "a" / "b" / "c" / "d" / "e" / "index.html").is_file()
    leaf1_html = (tmp_path / "_site" / "a" / "b" / "c" / "d" / "e" / "01" / "index.html").read_text(encoding="utf-8")
    assert "Root B" in leaf1_html
    assert "Leaf 2" in leaf1_html


def test_draft_and_unlisted_zero_leak_audit(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text('[site]\ntitle = "NoLeak"\nurl = "https://example.org"\n', encoding="utf-8")
    c = tmp_path / "content"
    c.mkdir()
    (c / "pub.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "PublicNote", date: "2026-12-01", tags: ("Public",))\nHello.\n',
        encoding="utf-8",
    )
    (c / "draft.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "SecretDraftToken", date: "2026-12-02", tags: ("Public", "DraftTag"), draft: true)\n'
        'Link #link("/pub/")[back].\n',
        encoding="utf-8",
    )
    (c / "unlisted.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "UnlistedToken", date: "2026-12-03", tags: ("Public", "HiddenTag"), unlisted: true)\n'
        'Link #link("/pub/")[back].\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build()
    assert not stats.errors, stats.errors

    assert not (tmp_path / "_site" / "draft" / "index.html").exists()
    assert (tmp_path / "_site" / "unlisted" / "index.html").is_file()
    for rel in ("index.html", "archive/index.html", "tags/index.html", "rss.xml", "atom.xml", "sitemap.xml", "search-index.json", "pub/index.html"):
        text = (tmp_path / "_site" / rel).read_text(encoding="utf-8")
        assert "SecretDraftToken" not in text, f"draft leaked in {rel}"
        assert "UnlistedToken" not in text, f"unlisted leaked in {rel}"


def test_margin_notes_disabled_and_block_footnote_fallback(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text('[site]\ntitle = "NoMargin"\n[theme]\nmargin_notes = false\n', encoding="utf-8")
    c = tmp_path / "content"
    c.mkdir()
    (c / "fn.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Classic FN", date: "2026-12-01")\n'
        'Note with list#footnote[\n- item 1\n- item 2\n] and plain#footnote[Plain note.].\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build()
    assert not stats.errors, stats.errors
    html = (tmp_path / "_site" / "fn" / "index.html").read_text(encoding="utf-8")
    assert "has-margin-notes" not in html
    assert "tl-endnotes-all-inlined" not in html


def test_rapid_edit_invalidation_and_parallel_error_isolation(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text('[site]\ntitle = "Rapid"\n', encoding="utf-8")
    c = tmp_path / "content"
    c.mkdir()
    good = c / "good.typ"
    bad = c / "bad.typ"
    good.write_text('#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "V1", date: "2026-12-01")\nV1.\n', encoding="utf-8")
    bad.write_text('#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "BadOk", date: "2026-12-02")\nOk.\n', encoding="utf-8")

    b = SiteBuilder(tmp_path)
    assert not b.build().errors
    # Immediately mutate within the same second (tests racy-mtime 1s guard)
    time.sleep(0.01)
    good.write_text('#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "V2", date: "2026-12-01")\nV2.\n', encoding="utf-8")
    bad.write_text('#let broken = (\n', encoding="utf-8")

    s2 = b.build(compiler_mode="parallel")
    assert len(s2.errors) == 1 and "bad.typ" in s2.errors[0]
    assert "V2" in (tmp_path / "_site" / "good" / "index.html").read_text(encoding="utf-8")


def test_dual_themes_qianmo_and_cactus(tmp_path: Path) -> None:
    c = tmp_path / "content"
    c.mkdir()
    (c / "post.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Dual Theme Check", date: "2026-12-31")\n'
        '= Intro\nHello dual themes.\n',
        encoding="utf-8",
    )

    # Default theme: standalone qianmo
    (tmp_path / "site.toml").write_text('[site]\ntitle = "Dual"\n', encoding="utf-8")
    s1 = SiteBuilder(tmp_path).build(clean=True)
    assert not s1.errors, s1.errors
    assert (tmp_path / "_site" / "assets" / "qianmo.css").is_file()
    assert (tmp_path / "_site" / "assets" / "qianmo.js").is_file()
    q_html = (tmp_path / "_site" / "post" / "index.html").read_text(encoding="utf-8")
    assert "qianmo.css" in q_html and "qm-progress" in q_html and "qm-focus-toggle" in q_html
    assert "data-prose-switch" not in q_html and "cianel-prose-font" not in q_html

    # Alternate theme: independent cactus
    (tmp_path / "site.toml").write_text('[site]\ntitle = "Dual"\n[theme]\nname = "cactus"\n', encoding="utf-8")
    s2 = SiteBuilder(tmp_path).build(clean=True)
    assert not s2.errors, s2.errors
    assert (tmp_path / "_site" / "assets" / "cactus.css").is_file()
    assert (tmp_path / "_site" / "assets" / "site.js").is_file()
    c_html = (tmp_path / "_site" / "post" / "index.html").read_text(encoding="utf-8")
    assert "cactus.css" in c_html and "qm-focus-toggle" not in c_html


def test_overline_mathml_and_config_fonts_ui_prose(tmp_path: Path) -> None:
    c = tmp_path / "content"
    c.mkdir()
    (c / "logic.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Logic", date: "2026-12-31")\n'
        '$ Y = overline(A + B) $\n',
        encoding="utf-8",
    )
    (tmp_path / "site.toml").write_text(
        '[site]\ntitle = "Fonts"\n'
        '[theme.fonts]\n'
        'ui = \'"Custom UI", monospace\'\n'
        'prose = \'"Custom Prose", serif\'\n',
        encoding="utf-8",
    )
    s = SiteBuilder(tmp_path).build(clean=True)
    assert not s.errors, s.errors
    html = (tmp_path / "_site" / "logic" / "index.html").read_text(encoding="utf-8")
    assert 'class="cianel-overline"' in html
    assert "--font-ui:\"Custom UI\", monospace" in html
    assert "--font-prose:\"Custom Prose\", serif" in html
    assert "data-prose-switch" not in html
    assert "cianel-prose-font" not in html


def test_compat_v010_helpers_offline(tmp_path: Path) -> None:
    c = tmp_path / "content"
    c.mkdir()
    (c / "compat.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#import "@cianel/compat:0.1.0": compat-frame, compat-inline, paged-only, if-target\n'
        '#show: doc.with(title: "Compat Helpers", date: "2026-12-31")\n'
        '#show: paged-only(it => { set text(fill: red); it })\n'
        '#compat-frame(width: 240pt, dark_mode: "frame-bg")[#rect(width: 100pt, height: 24pt)]\n'
        'Inline: #compat-inline(dark_mode: "frame-bg")[#circle(radius: 5pt)]\n'
        'Target: #if-target(html: [web-branch], paged: [pdf-branch])\n',
        encoding="utf-8",
    )
    (tmp_path / "site.toml").write_text('[site]\ntitle = "Cianel"\n', encoding="utf-8")
    s = SiteBuilder(tmp_path).build(clean=True)
    assert not s.errors, s.errors
    html = (tmp_path / "_site" / "compat" / "index.html").read_text(encoding="utf-8")
    assert 'class="cianel-frame"' in html
    assert 'class="cianel-inline-frame"' in html
    assert "web-branch" in html and "pdf-branch" not in html


def test_unified_accordion_merges_tree_and_nested_toc(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text('[site]\ntitle = "AccSite"\n', encoding="utf-8")
    g = tmp_path / "content" / "guide"
    g.mkdir(parents=True)
    (g / "_meta.toml").write_text('title = "Guide"\ntree_root = true\n', encoding="utf-8")
    (g / "01.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Intro", date: "2026-12-01", order: 1)\n'
        '= Intro\nHello.\n',
        encoding="utf-8",
    )
    sections = "\n".join(f"= Sec {i}\n== Sub {i}\nText {i}.\n" for i in range(1, 9))
    (g / "02.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Dense", date: "2026-12-02", order: 2)\n'
        + sections,
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build(clean=True)
    assert not stats.errors, stats.errors
    html = (tmp_path / "_site" / "guide" / "02" / "index.html").read_text(encoding="utf-8")
    assert html.count('<aside class="tl-rail-left"') == 1
    assert 'data-toc-auto="true"' in html
    assert 'class="tl-acc-item is-active-doc has-children"' in html
    assert 'data-toc-group' in html
    assert "tl-sidebar-toc" not in html


def test_theme_inheritance_and_standalone_custom_theme(tmp_path: Path) -> None:
    import inspect
    import cianel.theme.loader as loader_mod

    # Theme loader must have zero dependency on cianel.plugins.
    src = inspect.getsource(loader_mod)
    assert "cianel.plugins" not in src

    c = tmp_path / "content"
    c.mkdir()
    (c / "note.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Theme Check", date: "2026-12-31")\n'
        '= Hello\nBody.\n',
        encoding="utf-8",
    )

    # Built-in qianmo & cactus inherit _base core.css/core.js cleanly.
    (tmp_path / "site.toml").write_text('[site]\ntitle = "T"\n[theme]\nname = "qianmo"\n', encoding="utf-8")
    assert not SiteBuilder(tmp_path).build(clean=True).errors
    q_html = (tmp_path / "_site" / "note" / "index.html").read_text(encoding="utf-8")
    for asset in ("tokens.css", "core.css", "qianmo.css", "core.js", "qianmo.js", "favicon.svg"):
        assert (tmp_path / "_site" / "assets" / asset).is_file()
    assert "core.css" in q_html and "core.js" in q_html

    (tmp_path / "site.toml").write_text('[site]\ntitle = "T"\n[theme]\nname = "cactus"\n', encoding="utf-8")
    assert not SiteBuilder(tmp_path).build(clean=True).errors
    for asset in ("tokens.css", "core.css", "cactus.css", "core.js", "site.js", "favicon.svg"):
        assert (tmp_path / "_site" / "assets" / asset).is_file()

    # Local standalone theme without `extends` works independently.
    custom = tmp_path / "themes" / "minimal"
    (custom / "templates").mkdir(parents=True)
    (custom / "assets").mkdir(parents=True)
    (custom / "theme.toml").write_text('name = "minimal"\nversion = "0.1.0"\nstyles = ["m.css"]\n', encoding="utf-8")
    (custom / "assets" / "m.css").write_text("body{color:black;}\n", encoding="utf-8")
    (custom / "templates" / "doc.html").write_text(
        '<!doctype html><html><head><title>{{ title }}</title></head><body>{{ body_html | safe }}</body></html>',
        encoding="utf-8",
    )
    (tmp_path / "site.toml").write_text('[site]\ntitle = "T"\n[theme]\nname = "minimal"\n', encoding="utf-8")
    s3 = SiteBuilder(tmp_path).build(clean=True)
    assert not s3.errors, s3.errors
    assert (tmp_path / "_site" / "assets" / "m.css").is_file()
    assert "<title>Theme Check</title>" in (tmp_path / "_site" / "note" / "index.html").read_text(encoding="utf-8")


def test_slide_deck_escaped_json_and_left_nav_accordion(tmp_path: Path) -> None:
    import html as html_lib

    (tmp_path / "site.toml").write_text('[site]\ntitle = "DeckNav"\n', encoding="utf-8")
    g = tmp_path / "content" / "talks"
    g.mkdir(parents=True)
    (g / "_meta.toml").write_text('title = "Talks"\ntree_root = true\n', encoding="utf-8")
    (g / "01-intro.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "Intro", order: 1)\nHi.\n',
        encoding="utf-8",
    )
    (g / "02-deck.typ").write_text(
        '#import "@cianel/core:0.1.0": slide-meta\n'
        '#set page(paper: "presentation-16-9")\n'
        '#slide-meta(title: "My Deck", order: 2, date: "2026-12-30", slide_titles: ("Opening", "Core Idea"))\n'
        '= Slide 1\n#pagebreak()\n= Slide 2\n#pagebreak()\n= Slide 3\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build(clean=True)
    assert not stats.errors, stats.errors
    slide_html = (tmp_path / "_site" / "talks" / "02-deck" / "index.html").read_text(encoding="utf-8")
    # Confirm data-slides HTML attribute is properly escaped and parses to a 3-item JSON array.
    raw_attr = slide_html.split('data-slides="', 1)[1].split('"', 1)[0]
    slides = json.loads(html_lib.unescape(raw_attr))
    assert len(slides) == 3
    assert all(s.endswith(".svg") for s in slides)
    # Confirm left sidebar accordion + slide titles + fallback Slide 03 + Focus toggle.
    assert '<aside class="tl-rail-left"' in slide_html
    assert 'href="#slide-1"' in slide_html and "Opening" in slide_html
    assert 'href="#slide-2"' in slide_html and "Core Idea" in slide_html
    assert 'href="#slide-3"' in slide_html and "Slide 03" in slide_html
    assert 'id="qm-focus-toggle"' in slide_html
    assert 'data-deck-bar' in slide_html


def test_brand_logo_3d_default_and_custom_avatar_handle(tmp_path: Path) -> None:
    c = tmp_path / "content"
    c.mkdir()
    (c / "a.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "Hello", date: "2026-12-31")\nBody.\n',
        encoding="utf-8",
    )

    # Default: 3D geometric SVG emblem + no handle pill
    (tmp_path / "site.toml").write_text('[site]\ntitle = "Brand"\n', encoding="utf-8")
    assert not SiteBuilder(tmp_path).build(clean=True).errors
    h1 = (tmp_path / "_site" / "a" / "index.html").read_text(encoding="utf-8")
    assert "tl-logo-svg" in h1 and "tl-logo-prism" in h1 and "tl-logo-seal" in h1
    assert "tl-site-handle" not in h1 and "tl-avatar-badge" not in h1

    # Custom avatar + user handle + subpath prefixing
    (tmp_path / "site.toml").write_text(
        '[site]\ntitle = "Brand"\nurl = "https://alice.github.io/notes"\nlogo = "/avatar.png"\nhandle = "@alice"\n',
        encoding="utf-8",
    )
    assert not SiteBuilder(tmp_path).build(clean=True).errors
    h2 = (tmp_path / "_site" / "a" / "index.html").read_text(encoding="utf-8")
    assert 'class="tl-avatar-badge"' in h2
    assert 'src="/notes/avatar.png"' in h2
    assert '<span class="tl-site-handle">@alice</span>' in h2


def test_slide_detection_ignores_prose_and_code_blocks(tmp_path: Path) -> None:
    import html as html_lib

    (tmp_path / "site.toml").write_text('[site]\ntitle = "SlideDetect"\n', encoding="utf-8")
    c = tmp_path / "content"
    c.mkdir()
    # Regular doc discussing touying / touying-html and showing fenced code examples must stay a `doc`.
    (c / "guide.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Slides Guide", date: "2026-12-30")\n'
        'You can mention touying or `touying-html` and `#slide-meta(...)` in prose.\n\n'
        '```typst\n'
        '#import "@local/touying-html:0.1.0": *\n'
        '#slide-meta(title: "Snippet Only")\n'
        '```\n',
        encoding="utf-8",
    )
    # Slide deck mentioning `touying-html` in prose must compile as SVG slides, not plain deck.html.
    (c / "deck.typ").write_text(
        '#import "@cianel/core:0.1.0": slide-meta\n'
        '#set page(paper: "presentation-16-9")\n'
        '#slide-meta(title: "Real Deck", date: "2026-12-31", slide_titles: ("Intro",))\n'
        'Optional `touying-html` mode falls back to SVG slides.\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build(clean=True)
    assert not stats.errors, stats.errors
    assert not (tmp_path / "_site" / "guide" / "deck.html").exists()
    assert not (tmp_path / "_site" / "guide" / "slide-1.svg").exists()
    assert (tmp_path / "_site" / "deck" / "slide-1.svg").is_file()
    assert not (tmp_path / "_site" / "deck" / "deck.html").exists()
    deck_html = (tmp_path / "_site" / "deck" / "index.html").read_text(encoding="utf-8")
    raw_attr = deck_html.split('data-slides="', 1)[1].split('"', 1)[0]
    slides = json.loads(html_lib.unescape(raw_attr))
    assert len(slides) == 1 and slides[0].endswith("slide-1.svg")


def test_local_knowledge_base_split_and_cascading_pdf(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text(
        '[site]\ntitle = "KB"\n'
        '[build]\npdf = false\n'
        '[publish]\ndefault_publish = true\nlocal_only = ["vault/**"]\n',
        encoding="utf-8",
    )
    c = tmp_path / "content"
    (c / "private_dir").mkdir(parents=True)
    (c / "vault").mkdir(parents=True)
    (c / "handouts").mkdir(parents=True)

    # Visibility cascade: folder publish=false, child override publish:true, and local_only glob
    (c / "public.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "Public", date: "2026-12-31")\nOpen.\n',
        encoding="utf-8",
    )
    (c / "private_dir" / "_meta.toml").write_text('title = "Private"\npublish = false\n', encoding="utf-8")
    (c / "private_dir" / "secret.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "Secret", date: "2026-12-30")\nLocal.\n',
        encoding="utf-8",
    )
    (c / "private_dir" / "promoted.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "Promoted", date: "2026-12-29", publish: true)\nNow public.\n',
        encoding="utf-8",
    )
    (c / "vault" / "notes.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "Vault", date: "2026-12-28")\nLocal vault.\n',
        encoding="utf-8",
    )

    # PDF 3-level cascade: [build].pdf=false -> folder pdf=true -> child pdf:false opt-out & root pdf:true opt-in
    (c / "handouts" / "_meta.toml").write_text('title = "Handouts"\npdf = true\n', encoding="utf-8")
    (c / "handouts" / "sheet.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "Sheet", date: "2026-12-27")\nInherited PDF.\n',
        encoding="utf-8",
    )
    (c / "handouts" / "no-pdf.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "No PDF", date: "2026-12-26", pdf: false)\nWeb only.\n',
        encoding="utf-8",
    )
    standalone = c / "one-off.typ"
    standalone.write_text(
        '#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "One Off", date: "2026-12-25", pdf: true)\nOpt-in.\n',
        encoding="utf-8",
    )

    # 1. Production build excludes secret + vault; generates exactly 2 PDFs
    builder = SiteBuilder(tmp_path)
    s_prod = builder.build(clean=True)
    assert not s_prod.errors, s_prod.errors
    assert s_prod.pdf_compiled == 2
    assert (tmp_path / "_site" / "public" / "index.html").is_file()
    assert (tmp_path / "_site" / "private_dir" / "promoted" / "index.html").is_file()
    assert not (tmp_path / "_site" / "private_dir" / "secret" / "index.html").exists()
    assert not (tmp_path / "_site" / "vault" / "notes" / "index.html").exists()
    assert (tmp_path / "_site" / "handouts" / "sheet" / "sheet.pdf").read_bytes().startswith(b"%PDF-")
    assert "↓ PDF" in (tmp_path / "_site" / "handouts" / "sheet" / "index.html").read_text(encoding="utf-8")
    assert not (tmp_path / "_site" / "handouts" / "no-pdf" / "no-pdf.pdf").exists()
    assert "↓ PDF" not in (tmp_path / "_site" / "handouts" / "no-pdf" / "index.html").read_text(encoding="utf-8")
    assert (tmp_path / "_site" / "one-off" / "one-off.pdf").read_bytes().startswith(b"%PDF-")

    # 2. Warm rebuild hits PDF cache
    s_warm = builder.build()
    assert not s_warm.errors and s_warm.pdf_compiled == 0

    # 3. Local build includes secret + vault with [LOCAL] badge (not [DRAFT])
    s_local = builder.build(include_local=True)
    assert not s_local.errors
    sec_html = (tmp_path / "_site" / "private_dir" / "secret" / "index.html").read_text(encoding="utf-8")
    vlt_html = (tmp_path / "_site" / "vault" / "notes" / "index.html").read_text(encoding="utf-8")
    assert "[LOCAL]" in sec_html and "[DRAFT]" not in sec_html
    assert "[LOCAL]" in vlt_html and "[DRAFT]" not in vlt_html

    # 4. Turning pdf: false prunes the stale PDF orphan on a full production rebuild
    standalone.write_text(
        '#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "One Off", date: "2026-12-25", pdf: false)\nNow web only.\n',
        encoding="utf-8",
    )
    s_pruned = builder.build(include_local=False)
    assert not s_pruned.errors
    assert not (tmp_path / "_site" / "one-off" / "one-off.pdf").exists()
    assert "↓ PDF" not in (tmp_path / "_site" / "one-off" / "index.html").read_text(encoding="utf-8")


def test_folder_index_and_single_doc_folder_have_left_nav(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text('[site]\ntitle = "NavAll"\n', encoding="utf-8")
    c = tmp_path / "content"
    (c / "docs" / "guide").mkdir(parents=True)
    (c / "solo").mkdir(parents=True)

    (c / "docs" / "_meta.toml").write_text('title = "Documentation"\ntree_root = true\n', encoding="utf-8")
    (c / "docs" / "index.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "Overview", date: "2026-12-31")\nHi.\n',
        encoding="utf-8",
    )
    # Subfolder has NO index.typ -> auto-generated folder.html must still render the left accordion rail.
    (c / "docs" / "guide" / "_meta.toml").write_text('title = "Guide"\ndescription = "Guides"\n', encoding="utf-8")
    (c / "docs" / "guide" / "01-start.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "Start", date: "2026-12-30", order: 1)\nGo.\n',
        encoding="utf-8",
    )
    # Single-doc folder without _meta.toml must also get left-rail navigation.
    (c / "solo" / "only.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n#show: doc.with(title: "Only One", date: "2026-12-29")\nSolo.\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build(clean=True)
    assert not stats.errors, stats.errors

    guide_html = (tmp_path / "_site" / "docs" / "guide" / "index.html").read_text(encoding="utf-8")
    assert '<div class="tl-doc-layout has-nav">' in guide_html
    assert '<aside class="tl-rail-left"' in guide_html
    assert 'href="/docs/guide/" title="Guide" aria-current="page"' in guide_html
    assert 'class="tl-folder-index"' in guide_html

    solo_html = (tmp_path / "_site" / "solo" / "only" / "index.html").read_text(encoding="utf-8")
    assert '<aside class="tl-rail-left"' in solo_html
    solo_idx_html = (tmp_path / "_site" / "solo" / "index.html").read_text(encoding="utf-8")
    assert '<aside class="tl-rail-left"' in solo_idx_html


def test_all_links_clickable_and_chinese_tags_served(tmp_path: Path) -> None:
    import http.client
    import re
    import threading
    from cianel.engine.server import _Broadcaster, _ThreadedHTTPServer, _make_handler

    (tmp_path / "site.toml").write_text('[site]\ntitle = "UnicodeLinks"\n', encoding="utf-8")
    c = tmp_path / "content"
    (c / "zh").mkdir(parents=True)
    (c / "zh" / "index.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "中文总览", date: "2026-12-31", tags: ("中文/总览", "中文/指南"))\n'
        '跳转：#link("/docs/guide/")[指南]。\n',
        encoding="utf-8",
    )
    (c / "docs" / "guide").mkdir(parents=True)
    (c / "docs" / "guide" / "index.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Guide", date: "2026-12-30", tags: ("Docs/Guide",))\n'
        'Back to #link("/tags/中文/总览/")[中文总览].\n',
        encoding="utf-8",
    )
    (c / "about.typ").write_text(
        '#import "@cianel/core:0.1.0": page\n'
        '#show: page.with(title: "About", date: "2026-12-29")\n'
        'About page.\n',
        encoding="utf-8",
    )

    out_dir = tmp_path / "_site"
    stats = SiteBuilder(tmp_path).build(clean=True)
    assert not stats.errors, stats.errors
    assert not any("Broken internal link" in w for w in stats.warnings), stats.warnings

    # Every row tag chip across list templates must be a clickable percent-encoded link.
    for rel in ("index.html", "archive/index.html", "tags/index.html", "tags/中文/总览/index.html"):
        html_txt = (out_dir / rel).read_text(encoding="utf-8")
        assert '<a class="tl-row-tag"' in html_txt, f"missing clickable row tag in {rel}"
        assert "/tags/%E4%B8%AD%E6%96%87/%E6%80%BB%E8%A7%88/" in html_txt, f"unencoded Chinese tag href in {rel}"

    # Verify percent-encoded Chinese tag URLs and every internal link return HTTP 200 via DevHandler.
    srv = _ThreadedHTTPServer(("127.0.0.1", 0), _make_handler(out_dir, _Broadcaster()))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        checked: set[str] = set()
        for html_file in sorted(out_dir.rglob("*.html")):
            txt = html_file.read_text(encoding="utf-8")
            for href in re.findall(r'href="([^"]+)"', txt):
                if href.startswith(("http://", "https://", "mailto:", "#", "//", "javascript:")):
                    continue
                path_only = href.split("#", 1)[0].split("?", 1)[0]
                if not path_only or path_only in checked:
                    continue
                checked.add(path_only)
                conn.request("GET", path_only)
                resp = conn.getresponse()
                resp.read()
                assert resp.status == 200, f"{path_only} returned {resp.status} (from {html_file.relative_to(out_dir)})"
        assert "/tags/%E4%B8%AD%E6%96%87/%E6%80%BB%E8%A7%88/" in checked
        assert "/tags/%E4%B8%AD%E6%96%87/" in checked

        # Nonexistent path serves custom 404.html with HTTP 404.
        conn.request("GET", "/does-not-exist/")
        resp = conn.getresponse()
        body = resp.read().decode("utf-8", errors="replace")
        assert resp.status == 404
        assert "404" in body
        conn.close()
    finally:
        srv.shutdown()
        srv.server_close()


def test_cache_save_retries_transient_permission_error(tmp_path: Path, monkeypatch) -> None:
    import json
    import os
    from cianel.engine.cache import CacheStore

    real_replace = os.replace
    attempts = {"count": 0}

    def flaky_replace(src, dst):
        attempts["count"] += 1
        if attempts["count"] <= 2:
            raise PermissionError(13, "Access denied")
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", flaky_replace)
    store = CacheStore(tmp_path / "cache", "0.15.1", "0.1.0")
    store.save()
    assert attempts["count"] == 3
    loaded = json.loads((tmp_path / "cache" / "manifest.json").read_text(encoding="utf-8"))
    assert loaded["schema_version"] == 1
    assert list((tmp_path / "cache").glob("*.tmp")) == []


def test_local_only_static_assets_not_leaked_and_root_meta_inherits(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text('[site]\ntitle = "VaultAssets"\n', encoding="utf-8")
    c = tmp_path / "content"
    (c / "local").mkdir(parents=True)
    (c / "_meta.toml").write_text("pdf = true\n", encoding="utf-8")
    (c / "public.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Public", date: "2026-12-31")\n'
        'Root inherits pdf.\n',
        encoding="utf-8",
    )
    (c / "local" / "_meta.toml").write_text("publish = false\n", encoding="utf-8")
    (c / "local" / "secret.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Secret", date: "2026-12-30")\n'
        'Hidden.\n',
        encoding="utf-8",
    )
    (c / "local" / "secret.txt").write_text("private attachment", encoding="utf-8")

    # Production build excludes local static asset and inherits root _meta.toml pdf = true.
    prod = SiteBuilder(tmp_path).build(clean=True, include_local=False)
    assert not prod.errors, prod.errors
    assert not (tmp_path / "_site" / "local" / "secret.txt").exists()
    assert (tmp_path / "_site" / "public" / "public.pdf").is_file()

    # Local build exposes the local static asset.
    local_res = SiteBuilder(tmp_path).build(include_local=True)
    assert not local_res.errors, local_res.errors
    assert (tmp_path / "_site" / "local" / "secret.txt").is_file()


def test_tag_slug_collisions_and_custom_404_and_base_path_urls(tmp_path: Path) -> None:
    (tmp_path / "site.toml").write_text(
        '[site]\ntitle = "Collisions"\nurl = "https://example.org"\nbase_path = "/notes"\n',
        encoding="utf-8",
    )
    c = tmp_path / "content"
    c.mkdir(parents=True)
    (c / "post.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Languages", date: "2026-12-31", tags: ("C++", "C#", "中文/总览"))\n'
        'Body.\n',
        encoding="utf-8",
    )
    (c / "404.typ").write_text(
        '#import "@cianel/core:0.1.0": page\n'
        '#show: page.with(title: "Custom Missing")\n'
        'Nothing here.\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build(clean=True)
    assert not stats.errors, stats.errors

    out = tmp_path / "_site"
    # Custom 404.typ emits root 404.html (not only 404/index.html).
    assert "Custom Missing" in (out / "404.html").read_text(encoding="utf-8")

    # Colliding tags C++ and C# receive distinct generated pages and links.
    post_html = (out / "post" / "index.html").read_text(encoding="utf-8")
    assert 'href="/notes/tags/c/"' in post_html
    assert 'href="/notes/tags/c-2/"' in post_html
    assert (out / "tags" / "c" / "index.html").is_file()
    assert (out / "tags" / "c-2" / "index.html").is_file()

    # Explicit base_path matches across canonical HTML, RSS, Atom, and Sitemap.
    assert '<link rel="canonical" href="https://example.org/notes/post/">' in post_html
    assert "https://example.org/notes/post/" in (out / "rss.xml").read_text(encoding="utf-8")
    assert "https://example.org/notes/post/" in (out / "atom.xml").read_text(encoding="utf-8")
    assert "https://example.org/notes/post/" in (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "Sitemap: https://example.org/notes/sitemap.xml" in (out / "robots.txt").read_text(encoding="utf-8")


def test_security_route_traversal_and_scalar_author_pdf_and_types_overlay(tmp_path: Path, monkeypatch) -> None:
    import pytest
    from cianel.engine.scanner import compute_route
    from cianel.plugins.builtins.search import SearchPlugin
    from cianel.plugins.manager import PluginManager

    with pytest.raises(ValueError):
        compute_route("a.typ", route_override="../../escape")
    with pytest.raises(ValueError):
        compute_route("a.typ", slug_override="../escape")

    # Scalar authors string compiles cleanly in PDF mode, and partial [types.page] preserves archive=False.
    (tmp_path / "site.toml").write_text(
        '[site]\ntitle = "Hardening"\n\n[types.page]\ntemplate = "blank.html"\n',
        encoding="utf-8",
    )
    c = tmp_path / "content"
    c.mkdir(parents=True)
    (c / "scalar.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Scalar Author", date: "2026-12-31", authors: "Ada", pdf: true)\n'
        'Single author PDF check.\n',
        encoding="utf-8",
    )
    builder = SiteBuilder(tmp_path, is_dev=True)
    pm = PluginManager(tmp_path, builder.config)
    pm.discover_and_setup()
    from cianel.engine.builder import BuildContext

    ctx = BuildContext(tmp_path, c, tmp_path / "_site", tmp_path / ".cianel-cache", builder.config, is_dev=True, content_types={})
    ctypes = pm.collect_content_types(ctx)
    assert ctypes["page"].index_in_archive is False
    assert ctypes["page"].index_in_tags is False
    assert ctypes["page"].index_in_feeds is False

    # post_build runs in dev mode, while SearchPlugin skips Pagefind when with_search_in_dev is False.
    called = {"search_which": False, "custom_post": False}

    class ProbePlugin:
        name = "probe"
        priority = 99
        def post_build(self, _ctx):
            called["custom_post"] = True

    orig_discover = PluginManager.discover_and_setup
    def patched_discover(self):
        orig_discover(self)
        from cianel.plugins.protocol import CianelPlugin
        class _P(CianelPlugin):
            name = "probe"
            priority = 99
            def post_build(self, _ctx):
                called["custom_post"] = True
        self.plugins.append(_P())

    monkeypatch.setattr(PluginManager, "discover_and_setup", patched_discover)
    monkeypatch.setattr("cianel.plugins.builtins.search.shutil.which", lambda _name: called.__setitem__("search_which", True) or None)

    stats = builder.build(clean=True, with_search_in_dev=False)
    assert not stats.errors, stats.errors
    assert (tmp_path / "_site" / "scalar" / "scalar.pdf").is_file()
    assert called["custom_post"] is True
    assert called["search_which"] is False
    assert isinstance(SearchPlugin(), SearchPlugin)


def test_qianmo_popover_excludes_figure_and_loc_refs() -> None:
    qianmo_dir = Path(__file__).resolve().parent.parent / "src" / "cianel" / "themes" / "qianmo" / "assets"
    js = (qianmo_dir / "qianmo.js").read_text(encoding="utf-8")
    css = (qianmo_dir / "qianmo.css").read_text(encoding="utf-8")

    assert 'document.querySelectorAll(\'.tl-prose a[role="doc-biblioref"]\')' in js
    assert 'a[href^="#loc-"]' not in js
    assert 'target.tagName === "FIGURE"' not in js
    assert 'img, svg, picture, video, audio, script, iframe, object, embed, form' in js
    assert '.tl-prose [id^="loc-"]' in css and "scroll-margin-top:" in css
    assert ".qm-popover math[display=\"block\"]" not in css
    assert ".qm-popover .tl-table-wrap" not in css






