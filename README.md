<div align="center">

# Cianel

**A fast, extensible static personal homepage and technical blog engine built on Typst 0.15+**

*Cianel (浅墨) pairs a minimal Python (`uv`) micro-kernel with the HCI reading-first **`qianmo`** default theme and classic **`cactus`** theme over a shared `_base` core. Use one repo as your **local knowledge base**, **blog**, and **nested guide site** — keep private notes local-only in `cianel dev`, publish public pages cleanly, and attach opt-in **`↓ PDF`** download buttons wherever you want.*

<p>
  <a href="https://github.com/zhw31/cianel/blob/main/README.md"><strong>English</strong></a> ·
  <a href="https://github.com/zhw31/cianel/blob/main/README_zh.md">简体中文</a>
</p>

<p>
  <a href="https://github.com/zhw31/cianel/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/zhw31/cianel/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/typst/typst"><img alt="Typst 0.15+" src="https://img.shields.io/badge/Typst-0.15%2B-239dad?logo=typst&logoColor=white"></a>
  <a href="https://www.python.org/"><img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776ab?logo=python&logoColor=white"></a>
  <a href="https://github.com/zhw31/cianel/blob/main/LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-a63d2f"></a>
</p>

<p>
  <a href="#quick-start">Quick Start</a> ·
  <a href="#documentation">Docs (EN / 中文)</a> ·
  <a href="#performance">Benchmarks</a> ·
  <a href="#theming-css-first">Theming</a> ·
  <a href="#plugins--typst-packages">Plugins</a> ·
  <a href="#cli-reference">CLI</a> ·
  <a href="#acknowledgements">Acknowledgements</a>
</p>

</div>

---

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/zhw31/cianel/main/docs/assets/preview-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/zhw31/cianel/main/docs/assets/preview-light.png">
    <img alt="Cianel bilingual documentation homepage preview in warm-paper light and charcoal dark modes" src="https://raw.githubusercontent.com/zhw31/cianel/main/docs/assets/preview-light.png" width="760">
  </picture>
</p>

<details>
<summary><strong>Preview nested documentation page (unified accordion, MathML, overline &amp; margin captions)</strong></summary>
<p align="center">
  <img alt="Cianel docs page showing unified accordion navigation, MathML equations, table with right-margin caption, and callouts" src="https://raw.githubusercontent.com/zhw31/cianel/main/docs/assets/guide-light.png" width="840">
</p>
</details>

<details>
<summary><strong>Preview Tufted-style right-margin footnotes, marginnote, table &amp; SVG captions</strong></summary>
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/zhw31/cianel/main/docs/assets/margin-notes-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/zhw31/cianel/main/docs/assets/margin-notes-light.png">
    <img alt="Cianel Tufted-style wide-screen right-margin footnotes and captions" src="https://raw.githubusercontent.com/zhw31/cianel/main/docs/assets/margin-notes-light.png" width="840">
  </picture>
</p>
</details>

## Documentation

The **official bilingual documentation** lives directly inside [**`cianel-template`**](https://github.com/zhw31/cianel-template) — built with Cianel itself, so every guide also doubles as a live Typst example and starter site:

- **Live Bilingual Docs:** [English Docs](https://zhw31.github.io/cianel-template/docs/) · [简体中文文档](https://zhw31.github.io/cianel-template/zh/) *(served from `cianel-template`)*

| Chapter | English Source (`.typ`) | 简体中文源码 (`.typ`) |
| :--- | :--- | :--- |
| Overview & Roadmap | [`docs/index.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/index.typ) | [`zh/index.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/index.typ) |
| Getting Started & Deployment | [`guide/01-getting-started.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/guide/01-getting-started.typ) | [`guide/01-getting-started.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/guide/01-getting-started.typ) |
| Writing & Typst Showcase | [`guide/02-writing-and-typst.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/guide/02-writing-and-typst.typ) | [`guide/02-writing-and-typst.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/guide/02-writing-and-typst.typ) |
| Configuration (`site.toml`) | [`guide/03-configuration.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/guide/03-configuration.typ) | [`guide/03-configuration.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/guide/03-configuration.typ) |
| Theming & Responsive Layout | [`customization/01-theming-and-layout.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/customization/01-theming-and-layout.typ) | [`customization/01-theming-and-layout.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/customization/01-theming-and-layout.typ) |
| Plugins & Typst Ecosystem | [`customization/02-plugins-and-ecosystem.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/customization/02-plugins-and-ecosystem.typ) | [`customization/02-plugins-and-ecosystem.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/customization/02-plugins-and-ecosystem.typ) |
| CLI Reference & Troubleshooting | [`customization/03-cli-and-troubleshooting.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/customization/03-cli-and-troubleshooting.typ) | [`customization/03-cli-and-troubleshooting.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/customization/03-cli-and-troubleshooting.typ) |
| Interactive Slide Deck Demo | [`slides/deck-demo.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/slides/deck-demo.typ) | [`slides/deck-demo.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/slides/deck-demo.typ) |
| Paper Reading Note Demo | [`slides/paper-note-demo.typ`](https://github.com/zhw31/cianel-template/blob/main/content/docs/slides/paper-note-demo.typ) | [`slides/paper-note-demo.typ`](https://github.com/zhw31/cianel-template/blob/main/content/zh/slides/paper-note-demo.typ) |

## Why Cianel?

Most Typst site workflows force a trade-off between heavyweight Node.js/WASM toolchains (which lag behind native Typst releases and packages) or single-purpose templates (which lack plugins, nested navigation, and fast incremental builds).

| Capability | Cianel | Typical Node/WASM SSG | Single-file Script |
| :--- | :--- | :--- | :--- |
| Runtime dependencies | **Python (`uv`) + native `typst` CLI** (`jinja2`, `watchfiles`) | Node.js + `node_modules` + WASM compiler | Python + `typst` CLI |
| `@preview/*` & `.wasm` plugins | **100% native** via 5-layer unified `--package-path` | Often lags behind CLI / sandbox quirks | Manual setup |
| Metadata extraction | **Single-pass** (`<meta name="cianel-meta">`) | Extra query/AST pass | Often regex or separate `typst query` |
| Incremental caching | **`--deps` JSON + reverse dependency graph** | Varies | Usually full rebuild |
| Content model | Unified `doc` + standalone `page` + recursive folders + `slide` | Fixed blog/docs split | Flat blog list |
| Slide decks on the web | **`touying-html`** or zero-dep **SVG deck + left outline** | Usually external PDF iframe | PDF download |
| Upstream upgrades | **Decoupled template repo** (`uv lock --upgrade-package`) | Template merge conflicts | Manual diffing |

**Key design choices:**
- **One repo, local vault + public site.** Two symmetric 3-level cascades (`site.toml` → `_meta.toml` → `.typ` header) control **`publish`** (local-only folders/notes previewed in `cianel dev` / `build --local` with `[LOCAL]`, omitted from production `_site/`) and **`pdf`** (opt-in cached `↓ PDF` download buttons; off by default via `[build].pdf = false`).
- **Symmetric 3-track layout & unified accordion.** Header, main column, and footer lock to the exact same center axis from `1140px` to `2560px+` ultrawide monitors (`0.00px` shift with margin notes or Focus mode `Z`). Folder trees and nested `h2`–`h4` outlines merge into one sticky left-rail accordion.
- **3D isometric SVG emblem & config-only typography.** Pure-code 3D geometric SVG brand mark with adaptive light/dark `favicon.svg`; swap in your own avatar/ID anytime via `[site].logo` and `[site].handle`. All fonts are controlled strictly in `site.toml`.
- **All-in-one config & auto RSS.** One self-documenting `site.toml` drives identity, homepage, footer, dev server, inline theme variables, and `[feeds]` (RSS 2.0, Atom 1.0, Sitemap, `robots.txt`). Leave `url = "auto"` to detect `CNAME` → `GITHUB_REPOSITORY` automatically.

## Quick Start

**Requirements:** Python `>= 3.11`, [`uv`](https://docs.astral.sh/uv/), and [`typst >= 0.15`](https://github.com/typst/typst).

```bash
# 1. Create your repo from https://github.com/zhw31/cianel-template ("Use this template") and clone it
git clone https://github.com/<you>/<your-site>.git
cd <your-site>

# 2. Install dependencies and verify your Typst environment
uv sync
uv run cianel doctor

# 3. Preview the bilingual docs live (includes drafts + CSS hot swap)
uv run cianel dev
```

For production builds:

```bash
uv run cianel build --profile    # Pure HTML/SVG output in _site/
```

## Performance

Measured on **200 synthetic Chinese/English Typst pages** with shared imports, display math, and syntax-highlighted code (`tests/bench_200_pages.py`, Typst `0.15.1`, Windows, Python `3.13.9`):

| Scenario | Wall Time | Hits / Compiled | Hit Rate | Notes |
| :--- | :---: | :---: | :---: | :--- |
| Cold build (`--mode bundle`) | **1.76s** | `0 / 200` | `0.0%` | 9 batches, 0 fallbacks, Typst 0.15 experimental bundle |
| Cold build (`--mode parallel`, default) | **3.13s** | `0 / 200` | `0.0%` | Exact per-page `--deps`, `ThreadPoolExecutor` |
| Warm build (0 edits, default) | **0.48s** | `200 / 0` | **`100.0%`** | `os.scandir`, `auto_reload=False`, cached `ThemeBundle`, 1s racy-mtime guard |
| Incremental build (1 file edited, default) | **0.55s** | `199 / 1` | **`99.5%`** | Only the single modified page recompiled |

## Theming (CSS-First)

Two thin built-in themes inherit declaratively from `themes/_base/` (`extends = "_base"`): **`qianmo`** (default — APCA-calibrated warm xuan-paper palette, progress bar, zero-shift Focus `Z`, ScholarPhi/alphaXiv reference previews, code copy buttons, heading `#` anchors) and **`cactus`** (classic Astro Cactus warm-paper palette). Override the 7 OKLCH tokens in `site.toml` or `themes/override/override.css`:

`--color-global-bg` · `--color-global-text` · `--color-muted` · `--color-link` · `--color-accent` · `--color-accent-2` · `--color-quote`

## Plugins & Typst Packages

- **5-layer unified `--package-path`** (low → high): OS local packages < `@cianel/*` < `@cianel-plugin/*` < `[[typst.local_packages]]` < project `./packages/` (incl. `.wasm` plugins). `@preview/*` resolves natively via Typst's cache.
- **8-hook `CianelPlugin` system:** Built-in `docs`, `slides`, `archive`, `tags`, `search`, `backlinks`, and `comments` (optional Giscus). Drop `.py` files into `plugins/` or ship via `entry_points(group="cianel.plugins")`.
- **Zero-code custom content types:** Declare `[types.<name>]` directly in `site.toml`.

## CLI Reference

| Command | Description |
| :--- | :--- |
| `cianel build [--mode parallel\|auto\|bundle] [--local] [--site-url URL] [--only ...] [--changed] [--since REF] [--with-drafts] [--clean] [--no-cache] [--profile]` | Build static site into `_site/` (public pages + opt-in `pdf: true` downloads; `--local` includes vault & drafts) |
| `cianel dev [--host ...] [--port ...] [--with-search] [--open]` | Start `watchfiles` + SSE live preview (includes local vault & drafts; defaults from `[dev]`) |
| `cianel publish <paths...> [--mark-published] [-m MSG] [--dry-run] [--push]` | Verify compile, gather `--deps`, and commit only related files |
| `cianel new <doc\|slide\|page> <path> [--title TITLE]` | Scaffold a new document inside `content/` |
| `cianel sync-packages [--update] [--dry-run]` | Clone or update `[[typst.local_packages]]` from Git |
| `cianel cache <stats\|clear\|prune>` | Inspect or clean `.cianel-cache/` |
| `cianel doctor [--json]` | Report Typst version, plugins, staged packages, and Pagefind |

## Acknowledgements

Cianel owes much to the people behind these projects. Thank you for sharing your work.

- **[Typst](https://github.com/typst/typst)** — for reimagining modern typesetting with native speed, expressive scripting, and evolving HTML/MathML support that makes technical prose and mathematics a joy to write.
- **[Astro Theme Cactus](https://github.com/chrismwilliams/astro-theme-cactus)** — for showing how calm and enduring a minimalist personal site can be, inspiring the restrained layout skeleton and 7-variable OKLCH palette interface behind `cactus` and `qianmo`.
- **[Tufted-Blog-Template](https://github.com/Yousa-Mirage/Tufted-Blog-Template)** — for its lightweight Python and Typst workflow, Tufte-style margin notes, and thoughtful approach to keeping templates up to date.
- **[LXGW WenKai (`霞鹜文楷`)](https://github.com/lxgw/LxgwWenKai)** (SIL OFL-1.1) — for the warm, open-source Chinese–English reading typeface used in UI and prose.
- **[Maple Font (`Maple Mono NF CN`)](https://github.com/subframe7536/maple-font)** — for making code and mixed Chinese–English text a pleasure to read.
- **[Touying](https://github.com/touying-typ/touying)** — for nurturing Typst's presentation ecosystem and exploring interactive web slides.
- **[`uv`](https://github.com/astral-sh/uv), [Jinja2](https://github.com/pallets/jinja), and [watchfiles](https://github.com/samuelcolvin/watchfiles)** — for keeping Cianel's Python micro-kernel fast, dependable, and small.
- **[ScholarPhi](https://doi.org/10.1145/3411764.3445648)** (Head et al., CHI 2021) and **[alphaXiv](https://www.alphaxiv.org/)** — for inspiring [`qianmo`](https://github.com/zhw31/cianel/blob/main/src/cianel/themes/qianmo/README.md)'s reference previews, which let readers follow a citation without losing their place.

## Contributing & License

See [CONTRIBUTING.md](https://github.com/zhw31/cianel/blob/main/CONTRIBUTING.md), [SECURITY.md](https://github.com/zhw31/cianel/blob/main/SECURITY.md), and [CHANGELOG.md](https://github.com/zhw31/cianel/blob/main/CHANGELOG.md). Released under the [MIT License](https://github.com/zhw31/cianel/blob/main/LICENSE).
