// @preview/cianel:0.1.0 — Unified Typst Universe entrypoint for Cianel.
// Re-exports all document/metadata macros (`src/core.typ`) and HTML/PDF vector shims (`src/compat.typ`).
#import "src/core.typ": doc, post, note, paper, page, slide-meta, callout, proof, hr, marginnote
#import "src/compat.typ": in-frame, compat-frame, compat-inline, wrap-html, wrap-inline, paged-only, if-target
