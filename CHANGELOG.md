# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-31

### Added
- Typst 0.15+ static site engine with Python (`uv`) micro-kernel and zero Node.js/Rust runtime dependencies.
- Single-pass HTML + metadata extraction via `@cianel/core:0.1.0` (`<meta name="cianel-meta">`), eliminating separate `typst query` passes.
- Persistent `--deps --deps-format json` incremental cache (`.cianel-cache/manifest.json`) with in-memory reverse dependency graph, per-build hash memoization, racy-mtime-guarded stat shortcut, and compact JSON persistence.
- Parallel (`ThreadPoolExecutor`, default) and experimental Typst 0.15 `bundle` batch compilation channels with automatic per-file fallback on syntax errors.
- Five-layer incremental unified `--package-path` staging (OS local packages < `@cianel/*` < `@cianel-plugin/*` < `[[typst.local_packages]]` < project `packages/`) supporting `@preview/*` and native `.wasm` plugins.
- `@cianel/core:0.1.0` (`#marginnote`) and `@cianel/compat:0.1.0` (`#compat-frame` / `#wrap-html`) for inline SVG rendering of coordinate-based packages via `html.frame()`.
- Tufted-style right-margin footnotes (`tl-sidenote` phrasing-safe injection with mobile tap-to-expand fallback) and promoted right-margin figure/table captions on wide screens.
- Auto-configured `site.url` resolution (`CNAME` / `GITHUB_REPOSITORY` / `--site-url`) and all-in-one `site.toml` covering `[feeds]` (RSS 2.0, Atom 1.0, Sitemap, `robots.txt`), `[home]`, `[footer]`, `[dev]`, and inline `[theme.colors.*]` / `[theme.layout]` overrides.
- Default HCI & academic reading theme **`qianmo`** (浅墨) and classic **`cactus`** theme inheriting declaratively from shared `themes/_base/` (`theme.toml` `extends = "_base"`, `styles`, `scripts`, zero duplicated templates): symmetric 3-track center-locked fluid layout (`>= 1140px` up to `2560px+` ultrawide with zero horizontal shift across pages/notes/Focus mode), unified multi-level accordion merging folder tree and nested `h2`–`h4` TOC (`build_toc_tree` + ScrollSpy auto-collapse for dense docs), APCA-calibrated warm xuan-paper palette, config-only fonts, reading progress bar, zero-shift Focus (`Z`), ScholarPhi/alphaXiv reference previews, code copy buttons, clickable heading anchors, and pure-code SVG logo & auto light/dark `favicon.svg`.
- Isometric 3D geometric SVG brand emblem and matching adaptive light/dark `favicon.svg`, plus optional config-driven `site.logo` custom avatar badge and `site.handle` user ID pill.
- Fixed SVG slide deck `data-slides` HTML attribute escaping (`| tojson | forceescape`), migrated `slide.html` to the symmetric 3-track layout with unified left-rail accordion outline (`slide_titles` in `slide-meta`), URL `#slide-N` hash sync, `Home`/`End` navigation, next-slide preloading, and a stage progress bar.
- Engine performance optimizations (`os.scandir` content walk, `DependencyGraph` resolve cache, Jinja2 `auto_reload=False` & `ThemeBundle`/template caching, byte-length `_write_if_changed`, `stat.S_ISREG`, and `heapq.nlargest` related-reading lookup): 200-page cold bundle `1.76s`, cold parallel `3.13s`, warm `0.48s`, incremental 1-edit `0.55s`.
- Decoupled core architecture: shared slug helpers in `cianel/text.py` (no `theme -> plugins` import), pure HTML post-processing extracted to `engine/html_post.py`, and `SiteBuilder` decomposed into cohesive phase methods.
- Production SSG hardening: `base_path` subpath hosting (`| url` filter + body URL rewriting), default `404.html` & `.nojekyll`, orphan `_site/` cleanup, duplicate-route & broken-internal-link warnings, canonical/OpenGraph meta tags, skip-link, `@media print`, XSS hardening in `raw.html` & inline CSS, RFC-3986 XML feed URL encoding, and Typst single-string list normalization.
- Comprehensive edge-case test suite (`tests/test_edge_cases.py`).
- 8-hook `CianelPlugin` system (`docs`, `slides`, `archive`, `tags`, `search`, `backlinks`, `comments`), drop-in `plugins/*.py`, `entry_points(group="cianel.plugins")`, and zero-code `[types.*]` definitions.
- Unified `doc` type (essays, tutorials, course notes, optional paper citation line), standalone `page` type, and arbitrary-depth recursive folder trees with auto/custom landing pages, breadcrumbs, and cross-subfolder DFS prev/next links.
- Unified local-knowledge-base + public blog/guide architecture with two symmetric 3-level cascades (`site.toml` -> `_meta.toml` -> `.typ` header): `publish` (`[publish].local_only`, `cianel build --local`, `[LOCAL]` badges) and opt-in `pdf` (`[build].pdf = false` default, cached parallel PDF compilation, quiet `↓ PDF` download button, automatic orphan pruning). Removed the separate `cianel pdf` CLI subcommand (7 concise commands remain).
- Selective publishing workflow (`default_publish`, `draft`/`publish`/`unlisted`, `.cianelignore`, `cianel build --only/--changed/--since`, and `--deps`-aware `cianel publish`).
- Default responsive `cactus` theme inspired by Astro Theme Cactus with 7 semantic OKLCH variables (warm paper & cinnabar), `Maple Mono NF CN`, light/dark toggle, and configurable copyright/license notices.
- Single-command `cianel dev` live preview server (`watchfiles` + SSE reload and zero-refresh CSS hot swap).
- 200-page synthetic benchmark (`tests/bench_200_pages.py`) and cross-platform pytest suite.
- Multi-registry release scaffolding: unified `@preview/cianel:0.1.0` Typst Universe package (`typst-package/`), PyPI OIDC Trusted Publishing workflow (`.github/workflows/release.yml`), `scripts/prepare_release.py` release verifier/exporter, and lean sdist packaging.
- Stage-3 hardening: Windows lock-safe atomic writes (`retry_on_lock`), `tag_routes` inverted index for related reading, `encode_url_path`/`build_absolute_url` canonical feed and sitemap URL encoding, `@local/zoetrope:0.1.0` requirement note for `touying-html`, normalized POSIX tar modes in release exports, and a Typst `0.14.0` package compatibility CI job.
