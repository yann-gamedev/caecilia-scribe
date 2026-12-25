// Copyright 2026 Christian Bagus Prasetya
// SPDX-License-Identifier: Apache-2.0
// Links each block on the page image to the Markdown it became, and copies commands.

const spots = [...document.querySelectorAll(".spot")];
const pieces = [...document.querySelectorAll(".piece")];
const result = document.getElementById("result");
const note = document.getElementById("note");
const calm = matchMedia("(prefers-reduced-motion: reduce)");

function select(id, scroll) {
  const spot = spots.find((s) => s.dataset.id === id);
  spots.forEach((s) => s.setAttribute("aria-pressed", String(s === spot)));
  note.textContent = spot.dataset.note;
  const piece = pieces.find((p) => p.dataset.ids.split(" ").includes(id));
  pieces.forEach((p) => p.classList.toggle("on", p === piece));
  if (piece && scroll) {
    // Scroll only the result panel, never the whole page.
    const top = piece.offsetTop - (result.clientHeight - piece.offsetHeight) / 2;
    result.scrollTo({ top: Math.max(0, Math.min(top, piece.offsetTop - 16)), behavior: calm.matches ? "auto" : "smooth" });
  }
}

spots.forEach((s) => s.addEventListener("click", () => select(s.dataset.id, true)));
pieces.forEach((p) => p.addEventListener("click", () => select(p.dataset.ids.split(" ")[0], false)));

document.querySelectorAll(".cmd button").forEach((button) => {
  button.addEventListener("click", async () => {
    const code = button.previousElementSibling;
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = "Tersalin";
    } catch {
      getSelection().selectAllChildren(code);
      button.textContent = "Tekan Ctrl+C";
    }
    setTimeout(() => (button.textContent = "Salin"), 2000);
  });
});
