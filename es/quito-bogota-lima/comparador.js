(() => {
  const panel = document.getElementById("comparador");
  if (!panel) return;

  const base = panel.querySelector('select[name="desde"]');
  const compared = panel.querySelector('select[name="hasta"]');
  const results = [...panel.querySelectorAll(".andes-changes tbody tr")];
  const cards = [...panel.querySelectorAll(".px-card")];
  const formatter = new Intl.NumberFormat("es", {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1
  });

  function report() {
    const initial = panel.querySelectorAll(`.andes-data tr[data-month="${base.value}"]`);
    const final = panel.querySelectorAll(`.andes-data tr[data-month="${compared.value}"]`);
    const firstMonth = base.selectedOptions[0].textContent;
    const secondMonth = compared.selectedOptions[0].textContent;
    panel.querySelector("[data-period]").textContent = `de ${firstMonth} a ${secondMonth}`;
    panel.querySelector("[data-first]").textContent = firstMonth;
    panel.querySelector("[data-second]").textContent = secondMonth;
    panel.querySelector("[data-end-name]").textContent = secondMonth;

    for (const [index, comparison] of results.entries()) {
      const firstComfort = initial[index].cells[3];
      const secondComfort = final[index].cells[3];
      const delta = 100 * (Number(secondComfort.dataset.share) - Number(firstComfort.dataset.share));
      const magnitude = formatter.format(Math.abs(delta));
      const sign = Math.abs(delta) < 0.05 ? "" : (delta < 0 ? "−" : "+");
      comparison.cells[1].textContent = firstComfort.textContent;
      comparison.cells[2].textContent = secondComfort.textContent;
      comparison.cells[3].textContent = sign + magnitude;

      const bands = final[index].querySelectorAll("[data-share]");
      const bars = cards[index].querySelectorAll(".px-strip > span");
      const labels = cards[index].querySelectorAll("dd");
      bands.forEach((band, i) => {
        bars[i].style.width = `${100 * Number(band.dataset.share)}%`;
        labels[i].textContent = band.textContent;
      });
    }

    const x = (Number(compared.value) - 1) * 10;
    const marker = panel.querySelector(".px-marker");
    marker.setAttribute("x1", x);
    marker.setAttribute("x2", x);
    marker.removeAttribute("hidden");
    panel.querySelectorAll(".px-x span").forEach((tick, i) => {
      tick.classList.toggle("px-current", i + 1 === Number(compared.value));
    });
  }

  base.addEventListener("change", report);
  compared.addEventListener("change", report);
  report();
  panel.querySelector(".px-controls").hidden = false;
})();
