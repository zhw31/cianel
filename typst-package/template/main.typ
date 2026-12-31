#import "@preview/cianel:0.1.0": doc, marginnote, callout, proof, hr, compat-frame, paged-only, if-target

#let paper-bg = rgb("#faf7f2")
#let ink = rgb("#2a2622")
#let accent = rgb("#a63d2f")
#let muted = rgb("#6e6558")
#let tint = rgb("#f2ece2")
#let border = rgb("#d8cebf")

// Match doc()'s paged margin (2.2cm) inside paged-only so HTML export emits zero `set page` warnings.
#show: paged-only(it => {
  set page(paper: "a4", margin: (x: 2.2cm, y: 2.2cm), fill: paper-bg)
  it
})
#set text(fill: ink, size: 10pt)
#set par(leading: 0.6em, justify: true)
#set block(spacing: 0.9em)
#show heading.where(level: 1): it => block(above: 1.25em, below: 0.5em, sticky: true)[
  #text(size: 12pt, weight: "bold", fill: accent)[#it.body]
]

#show: doc.with(
  title: "Dual-Target Technical Note",
  date: "2026-12-31",
  authors: ("Your Name",),
  tags: ("notes", "cianel"),
  summary: "Starter document for Cianel static sites and standalone PDF output.",
)

Write technical essays, proofs, and diagrams once, then compile cleanly to either a responsive HTML/MathML web page or a standalone paged PDF. On wide screens, inline notes float into the right margin as Tufted-style sidenotes#marginnote[In HTML builds this renders as a `<span class="tl-marginnote">` in the right margin; on mobile it sits inline, and in paged PDF it becomes a standard footnote.]; — in paged output they gracefully fall back to footnotes.

= Notation & Summary

Cianel preserves native math in PDF and emits semantic MathML on the web, including a CSS-backed overbar shim for expressions such as De Morgan's law:

$ overline(A union B) = overline(A) inter overline(B) $

#figure(
  {
    set par(justify: false)
    table(
      columns: (1.05fr, 1.6fr, 1.35fr),
      inset: (x: 8pt, y: 5.5pt),
      stroke: 0.5pt + border,
      fill: (_, y) => if y == 0 { tint } else { white },
      align: (left, left, left),
      [*Primitive*], [*HTML / MathML*], [*Paged PDF*],
      [`marginnote`], [Right-margin sidenote (`role="note"`)], [Numbered footnote],
      [`callout`], [Semantic `<aside class="tl-callout">`], [Left-ruled shaded block],
      [`proof`], [Collapsible `<details>` disclosure], [Bordered derivation block],
      [`compat-frame`], [Inline SVG via `html.frame`], [Native vector figure],
    )
  },
  caption: [How core Cianel helpers adapt across HTML and paged PDF targets.],
)

#callout(title: "Dual-Target Authoring", type: "tip")[
  Keep document metadata in `doc.with(...)` and avoid unconditional `set document(...)` calls so the same source file builds under both standalone PDF export and Typst 0.15 HTML bundles.
]

#proof(title: "Quick Derivation")[
  Let $x$ be an arbitrary element of the universe $U$. Then $x in overline(A union B) arrow.l.r.double x in.not (A union B) arrow.l.r.double (x in.not A) and (x in.not B) arrow.l.r.double x in overline(A) inter overline(B)$. Thus the two sets are equal.#if-target(html: [ $square$], paged: [#h(1fr) $square$])
]

= Dual-Target Pipeline

Coordinate-based diagrams and pure vector layouts can be wrapped in `compat-frame` so they remain crisp inline SVGs in HTML and native vector graphics in PDF:

#let pipeline-node(title, subtitle, fill: paper-bg, stroke: border, title-color: ink) = box(
  width: 118pt,
  height: 52pt,
  fill: fill,
  stroke: 0.9pt + stroke,
  radius: 4pt,
  inset: (x: 8pt, y: 7pt),
)[
  #align(center + horizon)[
    #text(size: 9pt, weight: "bold", fill: title-color)[#title]
    #linebreak()
    #text(size: 7.4pt, fill: muted)[#subtitle]
  ]
]

#let arrow-right(width: 24pt) = box(width: width, height: 12pt)[
  #place(left + horizon, line(length: width - 4.5pt, stroke: 1pt + accent))
  #place(right + horizon, polygon(
    fill: accent,
    (0pt, -3pt),
    (5.5pt, 0pt),
    (0pt, 3pt),
  ))
]

#let branch-connectors = box(width: 40pt, height: 64pt)[
  // Incoming stem from middle of cianel node (y = 32pt) to split point (x = 14pt)
  #place(top + left, dx: 0pt, dy: 32pt, line(length: 14pt, stroke: 1pt + accent))
  // Vertical spine connecting upper box center (y = 14pt) and lower box center (y = 50pt)
  #place(top + left, dx: 14pt, dy: 14pt, line(start: (0pt, 0pt), end: (0pt, 36pt), stroke: 1pt + accent))
  // Upper branch + arrowhead into HTML / MathML Site (y = 14pt)
  #place(top + left, dx: 14pt, dy: 14pt, line(length: 21pt, stroke: 1pt + accent))
  #place(top + left, dx: 34.5pt, dy: 11pt, polygon(
    fill: accent,
    (0pt, 0pt),
    (5.5pt, 3pt),
    (0pt, 6pt),
  ))
  // Lower branch + arrowhead into Paged PDF (y = 50pt)
  #place(top + left, dx: 14pt, dy: 50pt, line(length: 21pt, stroke: 1pt + accent))
  #place(top + left, dx: 34.5pt, dy: 47pt, polygon(
    fill: accent,
    (0pt, 0pt),
    (5.5pt, 3pt),
    (0pt, 6pt),
  ))
]

#compat-frame(caption: [Cianel dual-target pipeline])[
  #box(
    fill: white,
    stroke: 0.6pt + border,
    radius: 6pt,
    inset: (x: 16pt, y: 14pt),
  )[
    #grid(
      columns: (auto, auto, auto, auto, auto),
      align: horizon,
      column-gutter: 0pt,
      pipeline-node(
        ".typ Source",
        "doc + marginnote\nmath & diagrams",
        fill: tint,
        stroke: accent,
        title-color: accent,
      ),
      arrow-right(),
      pipeline-node(
        "cianel",
        "@preview/cianel:0.1.0\ntarget() dispatch",
        fill: paper-bg,
        stroke: border,
      ),
      branch-connectors,
      stack(
        dir: ttb,
        spacing: 8pt,
        box(
          width: 126pt,
          height: 28pt,
          fill: paper-bg,
          stroke: 0.9pt + accent,
          radius: 4pt,
          inset: (x: 8pt, y: 4pt),
        )[
          #align(center + horizon)[
            #text(size: 8.5pt, weight: "bold", fill: accent)[HTML / MathML Site]
          ]
        ],
        box(
          width: 126pt,
          height: 28pt,
          fill: tint,
          stroke: 0.9pt + ink,
          radius: 4pt,
          inset: (x: 8pt, y: 4pt),
        )[
          #align(center + horizon)[
            #text(size: 8.5pt, weight: "bold", fill: ink)[Paged PDF]
          ]
        ],
      ),
    )
  ]
]

#hr()
#text(size: 8.5pt, fill: muted)[
  #if-target(
    html: [Rendered as semantic HTML with MathML and inline SVG via `cianel`.],
    paged: [Rendered as a standalone paged PDF document via `@preview/cianel:0.1.0`.],
  )
]
