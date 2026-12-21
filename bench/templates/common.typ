// Shared Typst settings for all synthetic templates (a pandoc partial named "common").
// Typst has no Indonesian hyphenation patterns; Turkish patterns follow a similar CV syllable
// structure, so they are used for hyphenation only. All localized strings are disabled below.
#set document(author: "caecilia-scribe synthetic", keywords: ("synthetic",))
#set text(font: "Libertinus Serif", size: 10pt, lang: "tr", hyphenate: true)
#set par(justify: true, leading: 0.62em, spacing: 0.9em)
#set smartquote(enabled: false)
#set heading(numbering: none)
#show heading: set text(size: 10.5pt, weight: "bold")
#show heading: set block(above: 1.1em, below: 0.7em)
#show heading.where(level: 2): set text(size: 11pt)

// Captions are written in full in the Markdown source ("Gambar 1. ..."), so Typst must not add
// its own supplement or numbering. This keeps the PDF text identical to the ground truth.
#set figure(supplement: none, numbering: none, gap: 0.6em)
#show figure.where(kind: table): set figure.caption(position: top)
#show figure.where(kind: image): set figure.caption(position: bottom)
#show figure: set block(breakable: true)
#set table(stroke: 0.5pt, inset: 4pt)
#set table.header(repeat: false)
#show table: set text(size: 9pt, hyphenate: false)
#show table: set par(justify: false)
#show raw: set text(font: "DejaVu Sans Mono", size: 8.5pt)
#show raw.where(block: true): set block(fill: luma(245), inset: 6pt, width: 100%)
#show math.equation: set text(font: "New Computer Modern Math")
#set list(indent: 0.6em)
#set enum(indent: 0.6em)
#set footnote.entry(separator: line(length: 30%, stroke: 0.5pt))
#show footnote.entry: set text(size: 8pt)

// Level-1 heading = document title.
#show heading.where(level: 1): it => block(width: 100%, below: 1.2em)[
  #align(center, text(size: 15pt, weight: "bold", it.body))
]
