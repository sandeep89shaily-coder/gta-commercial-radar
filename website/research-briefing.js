/* Browser-local research tools; no account, network request or email notification. */
(function () {
  "use strict";
  const headers = ["Project ID","Organization / profile title","Project","Location","Industry",
    "Recorded stage","Commercial status / research directions","Source milestone date","Publication timestamp",
    "Financial context — not open spend","Supplier research topics","Public inquiry route / described contact roles",
    "Project summary","Original source","ComIntel profile"];
  function csvCell(value) {
    let text = String(value ?? "");
    if (/^[\s\uFEFF]*[=+\-@]/.test(text) || /^[\t\r\n]/.test(text)) text = "'" + text;
    return '"' + text.replace(/"/g, '""') + '"';
  }
  function csvText(rows) {
    return "\uFEFF" + [headers, ...rows].map(row => row.map(csvCell).join(",")).join("\r\n") + "\r\n";
  }
  function isRecent(stamp, now, days) {
    const t = Date.parse(stamp || "");
    return Number.isFinite(t) && t <= now && now - t <= days * 86400000;
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = {csvCell, csvText, isRecent};
    return;
  }
  // Defer scripts execute before DOMContentLoaded; wait for the directory filter to initialize.
  function init() {
    const grid = document.getElementById("lc-cards");
    const toolbar = document.querySelector(".lc-toolbar");
    if (!grid || !toolbar) return;
    const clean = s => String(s || "").replace(/\s+/g, " ").trim();
    const text = (c, selector) => clean(c.querySelector(selector)?.textContent);
    function safeUrl(value, localOnly) {
      try {
        const u = new URL(value, location.origin);
        return u.protocol === "https:" && (!localOnly || (u.origin === location.origin &&
          /^\/(projects|original-50|detailed-projects)\/[a-z0-9-]+\.html$/i.test(u.pathname))) ? u.href : "";
      } catch (_) { return ""; }
    }
    function matching() {
      return Array.from(grid.querySelectorAll('.lc-card[data-kind="published"]'))
        .filter(c => !c.hidden && safeUrl(c.dataset.href, true));
    }
    function fields(c) {
      const d = c.dataset;
      const fallback = [text(c, ".lc-value"), ...Array.from(c.querySelectorAll(".lc-financial-basis")).map(n=>clean(n.textContent)),
        text(c, ".lc-value + .lc-note")].filter(Boolean).join(" — ");
      return [d.projectId, d.name, text(c, ".lc-card-title") || text(c,"h3"), d.location, d.industry,
        d.stage, (d.commercialTopics || d.commercial || "").split("|").join("; "), d.date, d.publicationAt, d.financialContext || fallback,
        (d.supplier || "").split("|").join("; "), d.contact === "route" ? ((d.contactRoles || "Unclassified public inquiry").split("|").join("; ") + " — buyer authority unconfirmed") : "Not established",
        text(c, ".lc-summary"), d.sourceUrl ? safeUrl(d.sourceUrl, false) : "", safeUrl(d.href, true)];
    }
    const box = document.createElement("section");
    box.className = "lc-briefing-tools";
    box.setAttribute("aria-label","Personalized research briefing and export");
    const title = document.createElement("h2");
    title.textContent = "Your commercial intelligence briefing";
    const note = document.createElement("p");
    note.textContent = "Use your current search filters or saved profiles to build a dated research briefing. Exports include published profiles only; topic matches are not confirmed purchasing requirements.";
    const actions = document.createElement("div");
    actions.className = "lc-briefing-actions";
    const status = document.createElement("p");
    status.setAttribute("role","status");
    const panel = document.createElement("div");
    panel.hidden = true;
    function action(label, fn) {
      const b = document.createElement("button");
      b.type = "button"; b.textContent = label; b.addEventListener("click",fn); actions.append(b); return b;
    }
    action("Download matching projects (CSV)", () => {
      const rows = matching().map(fields);
      if (!rows.length) { status.textContent = "No published profiles match your current filters."; return; }
      const url = URL.createObjectURL(new Blob([csvText(rows)], {type:"text/csv;charset=utf-8"}));
      const link = document.createElement("a");
      link.href = url; link.download = "comintel-project-research.csv";
      document.body.append(link); link.click(); link.remove();
      setTimeout(()=>URL.revokeObjectURL(url), 1000);
      status.textContent = "Prepared " + rows.length + " published profile rows for download.";
    });
    action("Show 7-day project briefing", () => {
      const now = Date.now();
      const rows = matching().filter(c => isRecent(c.dataset.publicationAt,now,7))
        .sort((a,b)=>Date.parse(b.dataset.publicationAt)-Date.parse(a.dataset.publicationAt));
      panel.replaceChildren(); panel.hidden = false;
      const h = document.createElement("h3");
      h.textContent = "Published within the last 7 days · " + rows.length + " matching profiles";
      panel.append(h);
      const intro = document.createElement("p");
      intro.textContent = "Snapshot of your current filters when you pressed the briefing button. Publication dates describe reviewed research, not necessarily new construction activity. No automatic alerts.";
      panel.append(intro);
      rows.slice(0,50).forEach(c => {
        const d = c.dataset, row = fields(c);
        const article = document.createElement("article");
        const link = document.createElement("a");
        link.href = row[14]; link.textContent = row[2] || row[1];
        const details = document.createElement("p");
        details.textContent = [d.location, d.commercial, "Published " + new Date(d.publicationAt).toLocaleDateString("en-CA",{timeZone:"America/Toronto"})].filter(Boolean).join(" · ");
        const summary = document.createElement("p");
        summary.textContent = text(c,".lc-change") || row[12];
        article.append(link,details,summary); panel.append(article);
      });
      status.textContent = rows.length > 50 ? "Showing the first 50 recent matches. Use the CSV export for all matching profiles." : rows.length + " recent published profiles match this briefing.";
    });
    action("Close briefing",()=>{panel.hidden=true; status.textContent="";});
    box.append(title,note,actions,status,panel);
    toolbar.after(box);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded",init,{once:true});
  else init();
})();
