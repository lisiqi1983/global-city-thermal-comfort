// Run before the inline styles. The app validates every selection again before
// using the data. Leave ambiguous legacy URLs to the normal loader.
(() => {
  const q = new URLSearchParams(location.search);
  if (!q.size) return;
  const root = new URL(document.documentElement.dataset.root, document.baseURI);
  function hint(path) {
    const link = document.createElement("link");
    link.rel = "preload";
    link.as = "fetch";
    link.crossOrigin = "anonymous";
    link.href = new URL(path, root);
    document.head.append(link);
  }
  const env = /^[0-7]$/.test(q.get("environment"));
  const all = (q.get("years") || "2006-2025") === "2006-2025" &&
    Number(q.get("start") ?? 1) === 1 && Number(q.get("end") ?? 12) === 12;
  const base = "site/custom-data/outdoor-v1/";
  const lo = Number(q.get("low") ?? (env && !q.has("high") ? 13 : 9));
  const hi = Number(q.get("high") ?? 26);
  if (q.get("unit") === "F" || !(lo >= 6 && lo <= 22 && hi >= 18 && hi <= 30 && hi-lo >= 3)) return;
  if (env) {
    if (!Number.isInteger(lo*2) || !Number.isInteger(hi*2)) return;
    if (all) {
      hint(base+"annual/grid.zbin");
      hint(base+"annual/"+(lo*2)+"-"+(hi*2)+".zbin");
    } else {
      hint(base+"cells.json");
      if (lo !== 13 || hi !== 26 || /^[234]$/.test(q.get("duration"))) {
        hint(base+"windows/calendar.zbin");
        hint(base+"windows/"+Math.floor(lo)+"-"+Math.floor(hi)+".zbin");
      } else if ((q.get("years") || "2006-2025") === "2006-2025") {
        hint(base+"opportunities-2006-2025.zbin");
      }
    }
  } else if (all && lo === 13 && hi === 26 && Number(q.get("cw") ?? 1) === 1 && Number(q.get("hw") ?? 1) === 1) {
    hint(document.documentElement.dataset.annual13);
  }
})();
