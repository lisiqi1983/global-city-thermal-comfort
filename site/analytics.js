(() => {
  "use strict";
  const cfg = typeof analyticsConfig !== "undefined" ? analyticsConfig : null;
  const meta = document.querySelector('meta[name="goatcounter-endpoint"]');
  const code = (cfg && typeof cfg.goatcounter_code === "string" ? cfg.goatcounter_code : "").trim();
  const hosts = cfg && Array.isArray(cfg.allowed_hosts) && cfg.allowed_hosts.length
    ? cfg.allowed_hosts : ["lisiqi1983.github.io"];
  const endpoint = code ? "https://" + code + ".goatcounter.com/count" : (meta ? meta.content.trim() : "");
  if (!endpoint || location.protocol !== "https:" || !hosts.includes(location.hostname)) return;

  const sent = new Set();
  function track(path, title) {
    if (sent.has(path) || !window.goatcounter || typeof window.goatcounter.count !== "function") return;
    sent.add(path);
    window.goatcounter.count({ path, title: title || path, event: true });
  }

  function inject() {
    if (document.querySelector("script[data-goatcounter]")) return;
    const s = document.createElement("script");
    s.async = true;
    s.src = "https://gc.zgo.at/count.js";
    s.setAttribute("data-goatcounter", endpoint);
    document.head.append(s);
  }

  function schedule() {
    const go = () => {
      if (typeof requestIdleCallback === "function") requestIdleCallback(inject, { timeout: 2500 });
      else setTimeout(inject, 0);
    };
    if (document.readyState === "complete") go();
    else window.addEventListener("load", go, { once: true });
  }

  document.addEventListener("click", event => {
    const cityLink = event.target.closest("a.city-link");
    if (cityLink) {
      const m = (cityLink.getAttribute("href") || "").match(/^#city-(\d+)$/);
      if (m) track("event/city-open/" + m[1], "Open city " + m[1]);
      return;
    }
    if (event.target.closest("#ranking-graphic button")) {
      const page = document.body.dataset.page || "story";
      track("event/export-png/" + page, "Export PNG " + page);
      return;
    }
    const dl = event.target.closest("a[download]:not([data-custom-csv])");
    if (dl) {
      const href = (dl.getAttribute("href") || "").split("?")[0].split("#")[0];
      const base = href.split("/").pop();
      if (base) track("event/download/" + base, "Download " + base);
    }
  });

  document.addEventListener("change", event => {
    const sel = event.target.closest("select#country");
    if (sel && sel.value) track("event/filter-country/" + sel.value, "Filter country " + sel.value);
  });

  window.addEventListener("custom:years", event => {
    if (event.detail) track("event/custom-years/" + event.detail, "Custom years " + event.detail);
  });
  window.addEventListener("custom:preset", event => {
    if (event.detail) track("event/custom-preset/" + event.detail, "Custom preset " + event.detail);
  });
  window.addEventListener("custom:share", () => track("event/custom-share", "Custom share link"));
  window.addEventListener("custom:csv", () => track("event/custom-csv", "Custom CSV download"));

  schedule();
})();
