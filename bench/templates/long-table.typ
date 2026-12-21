// Template: long-table — small single-column pages so tables break across pages.
// Header: journal/report name. Footer: "- N -".
$common()$

#set page(
  paper: "a5",
  margin: (x: 1.6cm, top: 2cm, bottom: 1.8cm),
  header: context [
    #set text(size: 8pt, style: "italic")
    $journal$
    #line(length: 100%, stroke: 0.4pt)
  ],
  footer: context align(center, text(size: 8pt)[- #counter(page).display() -]),
)

$body$
