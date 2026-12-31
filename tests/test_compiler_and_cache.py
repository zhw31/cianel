"""Tests for single-pass HTML+meta extraction, --deps cache, bundle fallback, and @cianel/compat."""

from __future__ import annotations

from pathlib import Path

from cianel.engine.builder import SiteBuilder
from cianel.engine.compiler import parse_typst_html


def _write_site_toml(root: Path, extra: str = "") -> None:
    (root / "site.toml").write_text(
        '[site]\ntitle = "TestSite"\nurl = "https://example.com"\n'
        '[plugins.search]\nenabled = true\nengine = "builtin"\n'
        + extra,
        encoding="utf-8",
    )


def test_parse_typst_html_escapes_and_dedups_mathml() -> None:
    raw = (
        '<!DOCTYPE html><html><head>'
        '<style>mtable.multiline-equation mtd { padding: 0; } mtd { math-style: compact; }</style>'
        '<style>.custom { color: red; }</style>'
        '</head><body>'
        '<meta name="cianel-meta" content="{&quot;title&quot;:&quot;A &lt;/script&gt; B&quot;,&quot;tags&quot;:[&quot;x/y&quot;]}">'
        '<h2>第一节 Intro</h2><p>Hello</p><h2>第一节 Intro</h2><h3>Sub</h3>'
        '</body></html>'
    )
    meta, body, toc, extra_styles = parse_typst_html(raw)
    assert meta["title"] == "A </script> B"
    assert meta["tags"] == ["x/y"]
    assert extra_styles == [".custom { color: red; }"]
    assert len(toc) == 3
    assert toc[0]["id"] != toc[1]["id"]
    assert toc[2]["level"] == 3
    assert f'id="{toc[0]["id"]}"' in body


def test_incremental_deps_invalidation_and_compat_frame(tmp_path: Path) -> None:
    _write_site_toml(tmp_path)
    content = tmp_path / "content"
    content.mkdir()
    helpers = tmp_path / "partials"
    helpers.mkdir()
    helper = helpers / "helper.typ"
    helper.write_text('#let greeting = "Hello v1"\n', encoding="utf-8")
    (content / "a.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#import "@cianel/compat:0.1.0": compat-frame\n'
        '#import "/partials/helper.typ": greeting\n'
        '#show: doc.with(title: "Doc A", date: "2026-12-30", tags: ("a/b",))\n'
        '= Heading\n'
        '#greeting\n'
        '#compat-frame[#rect(width: 2cm, height: 1cm)]\n',
        encoding="utf-8",
    )
    (content / "b.typ").write_text(
        '#import "@cianel/core:0.1.0": doc\n'
        '#show: doc.with(title: "Doc B", date: "2026-12-29")\n'
        '= Alone\nNo helper import.\n',
        encoding="utf-8",
    )

    builder = SiteBuilder(tmp_path)
    s1 = builder.build()
    assert not s1.errors
    assert s1.compiled == 2
    assert s1.cache_hits == 0

    out_a = (tmp_path / "_site" / "a" / "index.html").read_text(encoding="utf-8")
    assert "Hello v1" in out_a
    assert "cianel-frame" in out_a
    assert "<svg" in out_a

    # Second build: 100% cache hit
    s2 = builder.build()
    assert not s2.errors
    assert s2.cache_hits == 2
    assert s2.compiled == 0

    # Edit helper.typ: ONLY a.typ must recompile; b.typ must stay cached!
    helper.write_text('#let greeting = "Hello v2"\n', encoding="utf-8")
    s3 = builder.build()
    assert not s3.errors
    assert s3.compiled == 1
    assert s3.cache_hits == 1
    assert "Hello v2" in (tmp_path / "_site" / "a" / "index.html").read_text(encoding="utf-8")


def test_bundle_batch_and_error_fallback(tmp_path: Path) -> None:
    _write_site_toml(tmp_path)
    content = tmp_path / "content"
    content.mkdir()
    for i in range(6):
        (content / f"p{i}.typ").write_text(
            '#import "@cianel/core:0.1.0": doc\n'
            f'#show: doc.with(title: "Page {i}", date: "2026-12-0{i + 1}")\n'
            f'= Section {i}\nBody text $x^2 + {i}$.\n',
            encoding="utf-8",
        )

    builder = SiteBuilder(tmp_path)
    s1 = builder.build(compiler_mode="bundle")
    assert not s1.errors
    assert s1.mode_used == "bundle"
    assert s1.compiled == 6
    assert (tmp_path / "_site" / "p5" / "index.html").is_file()

    # Introduce syntax error in p2; batch must fall back and still succeed for healthy pages
    (content / "p2.typ").write_text("#let broken = (\n", encoding="utf-8")
    s2 = builder.build(compiler_mode="bundle", no_cache=True)
    assert s2.bundle_fallbacks >= 1
    assert len(s2.errors) == 1
    assert "p2.typ" in s2.errors[0]
    assert s2.compiled == 5


def test_all_typst_elements_html_and_pdf(tmp_path: Path) -> None:
    _write_site_toml(tmp_path)
    content = tmp_path / "content"
    content.mkdir()
    (content / "refs.bib").write_text(
        "@article{knuth1984,\n"
        "  author = {Donald E. Knuth},\n"
        "  title = {Literate Programming},\n"
        "  journal = {The Computer Journal},\n"
        "  year = {1984},\n"
        "}\n",
        encoding="utf-8",
    )
    sink = content / "sink.typ"
    sink.write_text(
        '#import "@cianel/core:0.1.0": doc, callout, proof, hr\n'
        '#import "@cianel/compat:0.1.0": compat-frame\n'
        '#show: doc.with(title: "All Typst Elements", date: "2026-12-31", tags: ("Typst",), pdf: true)\n'
        '#set math.equation(numbering: "(1)")\n'
        '#set heading(numbering: "1.1")\n'
        '\n'
        '= Heading 1 <sec:h1>\n'
        '== Heading 2\n'
        '=== Heading 3\n'
        '==== Heading 4\n'
        '\n'
        'Text with *bold*, _italic_, #underline[underline], #strike[strike], #overline[overline], '
        '#highlight[highlight], #smallcaps[SmallCaps], H#sub[2]O, x#super[2], `code`, '
        '#link("https://typst.app")[link], and note#footnote[Footnote with `code` and $x^2$.]. '
        'See @sec:h1, @tbl:demo, @eq:euler, and @knuth1984.\n'
        '\n'
        '- Bullet\n  - Nested bullet\n'
        '+ Enum\n  + Nested enum\n'
        '\n'
        '/ Typst: Modern typesetting.\n'
        '/ MathML: Native web math.\n'
        '\n'
        '#quote(block: true, attribution: [Donald Knuth])[Premature optimization is the root of all evil.]\n'
        '\n'
        '#line(length: 100%)\n'
        '\n'
        '#figure(\n'
        '  table(columns: 3, table.header([Metric], [Value], [Unit]), [Cold], [5.19], [s], [Warm], [1.36], [s]),\n'
        '  caption: [Benchmark table],\n'
        ') <tbl:demo>\n'
        '\n'
        '```python\n'
        'def fib(n: int) -> int:\n'
        '    # compute\n'
        '    return n if n < 2 else fib(n - 1) + fib(n - 2)\n'
        '```\n'
        '\n'
        '$ e^(hat(i) pi) + 1 = 0 $ <eq:euler>\n'
        '$ f(x) &= integral_0^x frac(sin t, t) dif t \\\n'
        '       &= cases(1 &"if" x = 0, sum_(k=0)^infinity ((-1)^k x^(2k+1)) / ((2k+1)!)) $\n'
        '$ A = mat(1, 2; 3, 4), quad vec(x, y) $\n'
        '\n'
        '#callout(title: "Tip", type: "tip")[Restrained `callout` styling.]\n'
        '#proof(title: "Show derivation")[Hidden details with $a^2 + b^2 = c^2$.]\n'
        '#compat-frame(caption: "SVG frame with native line")[#box(width: 8cm, height: 1.2cm, stroke: 0.7pt + rgb("#6e6558"))[#align(center + horizon)[#line(length: 4cm, stroke: 1pt + rgb("#9e3a2d"))]]]\n'
        '\n'
        '#bibliography("refs.bib", title: "References")\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build()
    assert not stats.errors, stats.errors
    html = (tmp_path / "_site" / "sink" / "index.html").read_text(encoding="utf-8")
    assert "<hr" in html
    assert 'class="tl-table-wrap"' in html
    assert "<figcaption" in html
    assert 'role="doc-endnotes"' in html
    assert 'role="doc-bibliography"' in html
    assert 'class="cianel-frame"' in html
    # Confirm `#line` inside `#compat-frame` stayed inside <svg> and did NOT become <hr> inside the figure
    frame_chunk = html.split('class="cianel-frame"', 1)[1].split("</figure>", 1)[0]
    assert "<svg" in frame_chunk and "<hr" not in frame_chunk

    # Opt-in web PDF download button + generated PDF next to index.html
    assert "↓ PDF" in html
    out_pdf = tmp_path / "_site" / "sink" / "sink.pdf"
    assert out_pdf.is_file() and out_pdf.read_bytes().startswith(b"%PDF-")


def test_tufted_sidenotes_marginnote_and_promoted_captions(tmp_path: Path) -> None:
    _write_site_toml(tmp_path)
    content = tmp_path / "content"
    content.mkdir()
    (content / "notes.typ").write_text(
        '#import "@cianel/core:0.1.0": doc, marginnote\n'
        '#import "@cianel/compat:0.1.0": compat-frame\n'
        '#show: doc.with(title: "Margin Notes", date: "2026-12-31")\n'
        'First#footnote[Simple inline note.] and multi#footnote[\n'
        'Para one.\n\nPara two.\n] plus#marginnote[Unnumbered note.]. See @tbl:cap.\n\n'
        '#figure(\n'
        '  table(columns: 2, [Cell#footnote[Table note stays at bottom.]], [Val]),\n'
        '  caption: [Table caption promoted.],\n'
        ') <tbl:cap>\n\n'
        '#compat-frame(caption: "SVG caption promoted")[#rect(width: 2cm, height: 1cm)]\n',
        encoding="utf-8",
    )

    stats = SiteBuilder(tmp_path).build()
    assert not stats.errors, stats.errors
    html = (tmp_path / "_site" / "notes" / "index.html").read_text(encoding="utf-8")
    assert "has-margin-notes" in html
    assert 'class="tl-sidenote"' in html
    assert 'class="tl-sidenote-p"' in html
    assert 'class="tl-marginnote"' in html
    assert 'class="cianel-frame-body"' in html
    assert "data-sidenote=" in html
    # Table-cell footnote stays visible in doc-endnotes and is NOT inlined into the table
    assert "tl-endnotes-all-inlined" not in html
    assert "tl-endnote-inlined" in html
    tbl_chunk = html.split('<figure id="loc-', 1)[1].split("</figure>", 1)[0]
    assert tbl_chunk.lstrip().startswith("<figcaption") or tbl_chunk.split(">", 1)[1].lstrip().startswith("<figcaption")
    assert 'class="tl-sidenote"' not in tbl_chunk
    # SVG frame caption is promoted before cianel-frame-body
    frame_chunk = html.split('class="cianel-frame"', 1)[1].split("</figure>", 1)[0]
    assert frame_chunk.index("<figcaption") < frame_chunk.index('class="cianel-frame-body"')


def test_build_toc_tree_nesting() -> None:
    from cianel.engine.html_post import build_toc_tree

    flat = [
        {"level": 3, "id": "lead", "text": "Leading H3"},
        {"level": 2, "id": "s1", "text": "Section 1"},
        {"level": 3, "id": "s1-1", "text": "Sub 1.1"},
        {"level": 4, "id": "s1-1-a", "text": "Sub 1.1.a"},
        {"level": 3, "id": "s1-2", "text": "Sub 1.2"},
        {"level": 2, "id": "s2", "text": "Section 2"},
    ]
    tree = build_toc_tree(flat)
    assert [n["id"] for n in tree] == ["lead", "s1", "s2"]
    assert tree[0]["children"] == []
    assert [c["id"] for c in tree[1]["children"]] == ["s1-1", "s1-2"]
    assert [c["id"] for c in tree[1]["children"][0]["children"]] == ["s1-1-a"]
    assert tree[2]["children"] == []

