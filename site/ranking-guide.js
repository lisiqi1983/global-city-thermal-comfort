/* Keep all six links and figures on the same city, including on language changes. */
(() => {
  const {initial, cities} = JSON.parse(document.getElementById("guide-data").textContent);
  const picker = document.getElementById("guide-city");
  const query = document.getElementById("guide-query");
  const current = document.getElementById("guide-current");
  const rows = [...document.querySelectorAll("#guide-results [data-guide-key]")];
  const collate = new Intl.Collator(locale);
  const names = Object.entries(cities).map(([id, [name, english]]) => ({
    id, name, terms: fold([name, english, id].join(" "))
  })).sort((a,b) => collate.compare(a.name, b.name));
  const url = new URL(location.href);
  let selected = url.searchParams.get("city");
  if (!Object.hasOwn(cities, selected)) selected = initial;

  function display(id, sync) {
    selected = id;
    const [name, , values] = cities[id];
    current.textContent = name;
    rows.forEach((row, index) => {
      const [rank, score] = values[index];
      row.querySelector(".guide-rank").textContent = decimal(rank, 0);
      row.querySelector(".guide-score").textContent = decimal(score, 1);
      row.querySelector("a.guide-open").hash = "city-" + id;
    });
    if (sync) {
      const target = new URL(location.href);
      target.searchParams.set("city", id);
      target.hash = "ranking-guide";
      saveState(target);
    }
  }

  function filter(sync) {
    const term = fold(query.value.trim());
    const matches = names.filter(city => city.terms.includes(term));
    const empty = !matches.length;
    picker.replaceChildren(...matches.map(city => new Option(city.name, city.id)));
    picker.disabled = empty;
    document.getElementById("guide-empty").hidden = !empty;
    document.getElementById("guide-table").hidden = empty;
    if (empty) return;
    if (matches.some(city => city.id === selected)) picker.value = selected;
    display(picker.value, sync);
  }

  query.addEventListener("input", () => filter(true));
  picker.addEventListener("change", () => display(picker.value, true));
  query.value = "";
  filter(false);
  document.getElementById("guide-controls").hidden = false;
})();
