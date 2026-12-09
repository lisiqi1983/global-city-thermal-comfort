(() => {
  const panel = document.querySelector(".pair-explorer");
  if (!panel) return;

  const windowSelect = panel.querySelector("[data-px-window]");
  const monthSelect = panel.querySelector("[data-px-month]");
  const figures = panel.querySelectorAll(".px-trend");
  const cards = panel.querySelectorAll(".px-card");

  function showSelection() {
    const period = windowSelect?.value || panel.dataset.defaultWindow;
    const month = Number(monthSelect.value);
    const table = panel.querySelector(`table[data-window="${period}"]`);
    const rows = table.querySelectorAll(`tr[data-month="${month}"]`);
    const monthName = monthSelect.selectedOptions[0].text;
    const windowName = windowSelect?.selectedOptions[0].text || "07:00–22:00";
    panel.querySelector(".px-selected").textContent = `${monthName} · ${windowName}`;

    figures.forEach((figure) => {
      figure.hidden = figure.dataset.window !== period;
      const marker = figure.querySelector(".px-marker");
      const x = (month - 1) * 10;
      marker.removeAttribute("hidden");
      marker.setAttribute("x1", x);
      marker.setAttribute("x2", x);
      figure.querySelectorAll(".px-x span").forEach((label, i) => {
        label.classList.toggle("px-current", i === month - 1);
      });
    });

    rows.forEach((row, i) => {
      const values = [...row.cells].slice(2).map((cell) => cell.textContent);
      cards[i].querySelectorAll(".px-strip span").forEach((bar, j) => {
        bar.style.width = values[j];
      });
      cards[i].querySelectorAll("dd").forEach((number, j) => {
        number.textContent = values[j];
      });
    });
  }

  monthSelect.addEventListener("change", showSelection);
  windowSelect?.addEventListener("change", showSelection);
  showSelection();
  panel.querySelector(".px-controls").hidden = false;
})();
