// Template: single-column — module/lecture-note layout. Footer: bare page number.
$common()$

#set page(
  paper: "a4",
  margin: (x: 2.5cm, y: 2.5cm),
  footer: context align(center, text(size: 9pt, counter(page).display())),
)

$body$
