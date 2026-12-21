// Template: two-column-journal — Indonesian journal layout.
// Header: journal name on every page. Footer: "Halaman N". Title spans both columns.
$common()$

#set page(
  paper: "a4",
  margin: (x: 1.8cm, top: 2.4cm, bottom: 2.2cm),
  columns: 2,
  header: context [
    #set text(size: 8.5pt, style: "italic")
    $journal$
    #line(length: 100%, stroke: 0.4pt)
  ],
  footer: context align(center, text(size: 8.5pt)[Halaman #counter(page).display()]),
)
#set columns(gutter: 0.8cm)
#show heading.where(level: 1): it => place(top, float: true, scope: "parent", clearance: 1.2em,
  align(center, text(size: 15pt, weight: "bold", it.body)))

$body$
