# cianel

Dual-target HTML and PDF document, margin-note, and vector compatibility helpers for [Cianel](https://github.com/zhw31/cianel) static sites. Write essays, paper notes, tutorials, and diagrams once, then compile them into responsive HTML/MathML pages or standalone PDFs.

To scaffold a full Cianel site with layout, styling, search, and deployment workflows, see [cianel-template](https://github.com/zhw31/cianel-template).

## Quick Start

Initialize the starter document from Typst Universe:

```sh
typst init @preview/cianel:0.1.0
```

## Examples

### Document with Margin Notes, Callouts, Proofs, and Dividers

```typst
#import "@preview/cianel:0.1.0": doc, marginnote, callout, proof, hr

#show: doc.with(
  title: "Notes on Dual-Target Publishing",
  date: "2026-12-31",
  authors: ("Your Name",),
  tags: ("notes", "cianel"),
  summary: "A concise note rendered cleanly to both HTML and PDF.",
)

Inline notes become right-margin sidenotes on wide web layouts#marginnote[In
paged PDF output, this automatically falls back to a footnote.].

#callout(title: "Authoring Tip", type: "tip")[
  Keep page metadata in `doc.with(...)` so HTML bundle builds and PDF exports
  share a single source of truth.
]

#proof(title: "Show derivation")[
  $ overline(A union B) = overline(A) inter overline(B) $
]

#hr()
```

### Vector Shims and Target-Aware Content

```typst
#import "@preview/cianel:0.1.0": compat-frame, compat-inline, paged-only, if-target

// Wrap coordinate-based graphics (e.g. CeTZ, Fletcher, Lilaq) so HTML builds
// emit crisp inline SVGs while PDF keeps native vector output.
#compat-frame(dark_mode: "auto", caption: [Pipeline overview])[
  #rect(width: 80pt, height: 28pt, radius: 4pt)[#align(center + horizon)[Source]]
]

// Inline SVG rendering for compact graphics or chemical formulas.
Inline badge: #compat-inline(dark_mode: "preserve")[#box(stroke: 0.6pt, inset: 2pt)[H₂O]]

// Apply a paged-only show rule without interfering with HTML export.
#show: paged-only(body => {
  set par(justify: true)
  body
})

// Branch content per output target.
#if-target(
  html: [Interactive web edition.],
  paged: [Print-ready PDF edition.],
)
```

### Slide Deck Metadata

```typst
#import "@preview/cianel:0.1.0": slide-meta

#slide-meta(
  title: "Architecture Overview",
  date: "2026-12-31",
  tags: ("slides", "talk"),
  event: "Reading Group",
  slide_titles: ("Motivation", "Dual-Target Pipeline", "Q&A"),
  slide_mode: "svg_slides",
)
```

## API Reference

| Symbol | Signature / Form | Description |
| --- | --- | --- |
| `doc` | `doc(title: "", date: none, updated: none, tags: (), summary: none, type: "doc", layout: none, order: none, chapter: none, publish: none, draft: false, unlisted: false, pdf: none, show_children: none, prose_font: none, width: none, toc: true, sidebar: true, comments: none, slug: none, route: none, authors: (), venue: none, year: none, arxiv: none, pdf_url: none, code_url: none, doi: none, tldr: none, status: none, event: none, license: none, custom_css: (), custom_js: (), extra: (:), body)` | Unified base document template emitting `<meta name="cianel-meta">` in HTML or `<cianel-meta>` metadata in PDF, adding a paged header, mapping `line` to `<hr>`, and shimming `math.overline` for MathML. |
| `post` | `post = doc` | Alias for `doc` for blog posts and essays. |
| `note` | `note = doc` | Alias for `doc` for technical and course notes. |
| `paper` | `paper = doc` | Alias for `doc` for paper reading notes. |
| `page` | `page = doc.with(type: "page", layout: "blank", toc: false, sidebar: false)` | Preset for standalone pages without table of contents or sidebar. |
| `slide-meta` | `slide-meta(title: "", date: none, updated: none, tags: (), summary: none, order: none, chapter: none, event: none, slide_titles: (), publish: none, draft: false, unlisted: false, pdf: none, slide_mode: none, emit_cover: none, license: none, slug: none, route: none, extra: (:))` | Emits metadata for Touying slide decks (`type: "slide"`, `layout: "slide"`) in HTML or paged targets. |
| `callout` | `callout(title: none, type: "note", body)` | Restrained callout block rendered as `<aside class="tl-callout" data-kind="...">` in HTML and a left-ruled shaded block in PDF. |
| `proof` | `proof(title: "Show derivation", body)` | Collapsible `<details class="tl-details">` disclosure in HTML and a bordered block in PDF. |
| `hr` | `hr()` | Horizontal divider rendered as `<hr>` in HTML and a subtle horizontal rule in PDF. |
| `marginnote` | `marginnote(body)` | Unnumbered right-margin note (`<span class="tl-marginnote" role="note">`) on wide HTML layouts, inline on mobile, and a `footnote` in PDF. |
| `in-frame` | `state("cianel-in-frame", false)` | State flag toggled inside `compat-frame` and `compat-inline` so HTML shims (such as `line` and `math.overline`) defer to vector rendering inside frames. |
| `compat-frame` | `compat-frame(dark_mode: "auto", width: auto, caption: none, inline_div: false, body)` | Wraps coordinate-based graphics or grid/block packages as inline SVGs via `html.frame` in HTML and native vector figures in PDF. `dark_mode` accepts `"auto"`, `"invert-hue"`, `"preserve"`, or `"frame-bg"`. |
| `compat-inline` | `compat-inline(dark_mode: "auto", body)` | Wraps inline vector/layout content in a `<span class="cianel-inline-frame">` SVG in HTML while keeping native rendering in PDF. |
| `wrap-html` | `wrap-html(fn, dark_mode: "auto", width: auto)` | Higher-order wrapper returning a function that renders `fn(..args)` through `compat-frame`. |
| `wrap-inline` | `wrap-inline(fn, dark_mode: "auto")` | Higher-order wrapper returning a function that renders `fn(..args)` through `compat-inline`. |
| `paged-only` | `paged-only(rule)` | Returns a show-rule wrapper that applies `rule(body)` only when `target() == "paged"`. |
| `if-target` | `if-target(html: none, paged: none)` | Renders distinct content for HTML web builds vs paged PDF exports. |

## Compiler Compatibility

- **Standalone PDF export**: Typst `>= 0.14.0`.
- **HTML/MathML static sites with Cianel**: Typst `>= 0.15.0` (uses HTML and Bundle export features).

## Acknowledgements

Thank you to [Typst](https://github.com/typst/typst) for expressive typesetting and native HTML and MathML export, and to [Touying](https://github.com/touying-typ/touying) for its work on presentations. Cianel's reading experience also draws on [Astro Theme Cactus](https://github.com/chrismwilliams/astro-theme-cactus), [Tufted-Blog-Template](https://github.com/Yousa-Mirage/Tufted-Blog-Template), [LXGW WenKai](https://github.com/lxgw/LxgwWenKai), [Maple Mono](https://github.com/subframe7536/maple-font), [ScholarPhi](https://doi.org/10.1145/3411764.3445648) (Head et al., CHI 2021), and [alphaXiv](https://www.alphaxiv.org/).

## License

This Typst package (`cianel`) and its starter template are licensed under **MIT-0** (MIT No Attribution); see `LICENSE`. The Cianel Python engine in the main repository is licensed under **MIT**.
