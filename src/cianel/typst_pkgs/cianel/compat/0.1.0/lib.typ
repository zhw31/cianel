// @cianel/compat:0.1.0 — HTML export compatibility shim for Typst Universe packages.

#let in-frame = state("cianel-in-frame", false)

/// Wrap coordinate-based graphics or grid/block packages (CeTZ, Fletcher, Lilaq, Zap,
/// Lovelace, Gentle-Clues, etc.) so they render as crisp inline SVGs in HTML export
/// and native vectors in PDF export.
/// dark_mode: "auto" | "invert-hue" | "preserve" | "frame-bg"
/// width: optional fixed box width (e.g. 400pt) for grid/block packages inside html.frame.
/// inline_div: set true when nesting inside `#figure(..., caption: [...]) <label>`.
#let compat-frame(dark_mode: "auto", width: auto, caption: none, inline_div: false, body) = context {
  if target() == "html" {
    let framed = {
      in-frame.update(true)
      if width != auto {
        box(width: width, body)
      } else {
        body
      }
      in-frame.update(false)
    }
    let tag = if inline_div { "div" } else { "figure" }
    let cls = if inline_div { "cianel-frame cianel-frame-inline" } else { "cianel-frame" }
    html.elem(
      tag,
      attrs: (
        class: cls,
        "data-cianel-frame": dark_mode,
      ),
      {
        html.elem("div", attrs: (class: "cianel-frame-body"), html.frame(framed))
        if caption != none and not inline_div {
          html.elem("figcaption", attrs: (class: "cianel-frame-caption"), caption)
        }
      },
    )
  } else if inline_div {
    body
  } else {
    figure(body, caption: caption)
  }
}

/// Render inline vector/layout packages (e.g. whalogen chemical formulas) as crisp inline SVGs.
#let compat-inline(dark_mode: "auto", body) = context {
  if target() == "html" {
    html.elem(
      "span",
      attrs: (
        class: "cianel-inline-frame",
        "data-cianel-frame": dark_mode,
      ),
      html.frame({
        in-frame.update(true)
        body
        in-frame.update(false)
      }),
    )
  } else {
    body
  }
}

/// Convenience higher-order wrappers for package entry functions.
#let wrap-html(fn, dark_mode: "auto", width: auto) = (..args) => compat-frame(
  dark_mode: dark_mode,
  width: width,
  fn(..args),
)

#let wrap-inline(fn, dark_mode: "auto") = (..args) => compat-inline(
  dark_mode: dark_mode,
  fn(..args),
)

/// Apply a paged/PDF-only show rule (e.g. Codly code frames) without interfering with HTML export.
#let paged-only(rule) = body => context {
  if target() == "paged" {
    rule(body)
  } else {
    body
  }
}

/// Render distinct content for HTML web builds vs paged PDF exports.
#let if-target(html: none, paged: none) = context {
  if target() == "html" {
    html
  } else {
    paged
  }
}
