/* Filter approved server-rendered project cards; no tracking or data submission. */
(function () {
  "use strict";
  const el = id => document.getElementById(id);
  const FRESH_MS = 72 * 60 * 60 * 1000;
  function matchesCommercialFilters(d, market, investment, depth) {
    if (market && d.market !== market) return false;
    if (depth === "detailed" && d.detailed !== "true") return false;
    if (depth === "brief" && (d.kind !== "published" || d.detailed === "true")) return false;
    if (depth === "tracking" && d.kind !== "tracking") return false;
    if (!investment) return true;
    if (d.kind !== "published") return false;
    const n = d.value === "" || d.value == null ? NaN : Number(d.value);
    const rankable = Number.isFinite(n) && n >= 0;
    if (investment === "unranked") return !rankable;
    if (!rankable) return false;
    if (investment === "under1") return n < 1e6;
    if (investment === "1to10") return n >= 1e6 && n < 1e7;
    if (investment === "10to100") return n >= 1e7 && n < 1e8;
    if (investment === "100to1000") return n >= 1e8 && n < 1e9;
    if (investment === "over1000") return n >= 1e9;
    return false;
  }
  const DISPLAY_BATCH = 24;
  function displayWindow(count, limit, view) {
    const shown = view === "map" ? count : Math.min(count, limit);
    return {shown, more: view !== "map" && shown < count};
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = {matchesCommercialFilters, displayWindow};
    return;
  }
  function fresh(kind, stamp, now = Date.now()) {
    const t = Date.parse(stamp);
    return (kind === "new" || kind === "updated") && Number.isFinite(t) && t <= now && now - t < FRESH_MS;
  }
  function badge(kind) {
    const b = document.createElement("span");
    b.className = "lc-fresh-badge lc-fresh-" + kind;
    b.textContent = kind === "new" ? "NEW" : "UPDATED";
    return b;
  }
  const home = el("lc-home-recent");
  if (home) {
    fetch("/lifecycle-publication-events.json", {cache:"no-cache"})
      .then(r => { if (!r.ok) throw Error("Unavailable"); return r.json(); })
      .then(events => {
        function renderHome() {
          const now = Date.now();
          const published = events.filter(e => ["new","updated"].includes(e.kind) && Number.isFinite(Date.parse(e.published_at)) && Date.parse(e.published_at) <= now)
            .sort((a,b) => Date.parse(b.published_at)-Date.parse(a.published_at));
          const recent = published.filter(e => fresh(e.kind,e.published_at,now));
          const rows = (recent.length ? recent : published).slice(0,6);
          const status = el("lc-home-status");
          if (status) status.textContent = recent.length ? "Latest six updates published in the last 72 hours (or fewer if available)." : "Latest recorded updates. No updates published in the last 72 hours.";
          const list = el("lc-home-list");
          list.replaceChildren();
          rows.forEach(e => {
            const card = document.createElement("article");
            card.className = "lc-home-card";
            const title = document.createElement("h3");
            const link = document.createElement("a");
            link.href = e.href; link.textContent = e.company;
            if (fresh(e.kind,e.published_at,now)) title.append(badge(e.kind), document.createTextNode(" "));
            title.append(link);
            const summary = document.createElement("p");
            summary.textContent = e.summary;
            const time = document.createElement("time");
            time.dateTime = e.published_at;
            time.textContent = "Published " + new Date(e.published_at).toLocaleDateString("en-CA",{timeZone:"America/Toronto"});
            card.append(title,summary,time); list.append(card);
          });
          if (!rows.length) list.textContent = "No published updates available. Browse the project directory below.";
          home.hidden = false;
        }
        renderHome();
        setInterval(renderHome, 60000);
      }).catch(() => { /* Keep the dated, server-rendered snapshot visible. */ });
  }
  const grid = el("lc-cards");
  if (!grid) return;
  const cards = Array.from(grid.querySelectorAll(".lc-card"));
  const inputs = ["lc-search","lc-industry","lc-location","lc-stage","lc-sort","lc-supplier","lc-commercial","lc-recency","lc-contact","lc-region","lc-investment","lc-depth","lc-contact-role"].map(el).filter(Boolean);
  // The homepage submits a native GET search to the full, already-rendered corpus.
  // Only recognized controls are initialized; query text is never inserted as HTML.
  const initialParams = new URLSearchParams(window.location.search);
  if (el("lc-search")) el("lc-search").value = (initialParams.get("q") || "").slice(0,300);
  const initialDepth = initialParams.get("depth");
  if (el("lc-depth") && ["detailed","brief","tracking"].includes(initialDepth)) {
    el("lc-depth").value = initialDepth;
    if (el("lc-advanced")) el("lc-advanced").open = true;
  }
  const normalize = value => String(value || "").normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g," ").trim();
  const searchable = new Map(cards.map(c => [c, normalize([c.dataset.projectId,c.dataset.name,c.dataset.search,c.textContent].join(" "))]));
  const titleText = c => normalize(c.querySelector("h3")?.textContent || c.dataset.name);
  const STORAGE_KEY = "comintel-research-watchlist-v1";
  const watch = el("lc-watchlist");
  let saved = new Set(), preferred = null, persistence = true;
  function profileKey(card) {
    if (card.dataset.kind !== "published" || !card.dataset.href) return "";
    try {
      const url = new URL(card.dataset.href, window.location.origin);
      return url.origin === window.location.origin && /^\/(projects|original-50|detailed-projects)\/[a-z0-9-]+\.html$/i.test(url.pathname) ? url.pathname : "";
    } catch (_) { return ""; }
  }
  const saveButtons = new Map();
  const setNotice = text => { if (el("lc-watch-status")) el("lc-watch-status").textContent = text; };
  function readWatchlist() {
    try {
      const value = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
      saved = new Set(Array.isArray(value.profiles) ? value.profiles.filter(x => typeof x === "string" && /^\/(projects|original-50|detailed-projects)\/[a-z0-9-]+\.html$/i.test(x)).slice(0,1000) : []);
      preferred = value.filters && typeof value.filters === "object" && !Array.isArray(value.filters) ? value.filters : null;
    } catch (_) { persistence = false; }
  }
  function storeWatchlist() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify({profiles:[...saved],filters:preferred})); persistence = true; }
    catch (_) { persistence = false; }
  }
  function refreshWatchlist(message) {
    saveButtons.forEach((button, key) => {
      button.textContent = saved.has(key) ? "★ Saved profile" : "☆ Save profile";
      button.setAttribute("aria-pressed", String(saved.has(key)));
    });
    const restore = el("lc-restore-search");
    if (restore) restore.disabled = !preferred;
    const count = cards.filter(c => saved.has(profileKey(c))).length;
    setNotice((message ? message + " " : "") + count + " saved profiles in this directory." + (persistence ? "" : " Browser storage unavailable; changes may disappear on reload."));
  }
  if (watch) {
    readWatchlist();
    watch.hidden = false;
    cards.forEach(card => {
      const key = profileKey(card);
      if (!key) return;
      const button = document.createElement("button");
      button.type = "button";
      button.className = "lc-save-profile";
      button.addEventListener("click", () => {
        if (saved.has(key)) saved.delete(key); else if (saved.size < 1000) saved.add(key);
        storeWatchlist(); refreshWatchlist(); render();
      });
      card.appendChild(button);
      saveButtons.set(key, button);
    });
    el("lc-saved-only").addEventListener("change", render);
    el("lc-save-search").addEventListener("click", () => {
      preferred = Object.fromEntries(inputs.map(i => [i.id, i.value]));
      storeWatchlist(); refreshWatchlist("Current filters saved.");
    });
    el("lc-restore-search").addEventListener("click", () => {
      if (!preferred) return;
      inputs.forEach(i => {
        const value = preferred[i.id];
        if (typeof value !== "string") return;
        if (i.tagName === "SELECT" && !Array.from(i.options).some(o => o.value === value)) return;
        i.value = value;
      });
      el("lc-saved-only").checked = false;
      if (el("lc-advanced") && inputs.some(i => i.closest("#lc-advanced") && i.value)) el("lc-advanced").open = true;
      view = "grid"; refreshWatchlist("Saved filters restored."); render();
    });
    el("lc-clear-saved").addEventListener("click", () => {
      saved.clear(); preferred = null; el("lc-saved-only").checked = false;
      try { localStorage.removeItem(STORAGE_KEY); persistence = true; } catch (_) { persistence = false; }
      refreshWatchlist("Saved research cleared."); render();
    });
    refreshWatchlist();
  }
  let view = "grid", map = null, markers = [], loading = null, selected = cards.slice();
  let displayLimit = DISPLAY_BATCH, filterSignature = null;
  let previousOrder = [];
  function applyDisplayWindow() {
    const windowState = displayWindow(selected.length, displayLimit, view);
    const shown = new Set(selected.slice(0, windowState.shown));
    // hidden is reserved for filter exclusion: exports and map use all matches.
    cards.forEach(c => c.classList.toggle("lc-beyond-window", !c.hidden && !shown.has(c)));
    const status = el("lc-display-count"), controls = el("lc-load-controls"), more = el("lc-load-more");
    if (status) {
      status.hidden = view === "map" || selected.length === 0;
      status.textContent = "Showing " + windowState.shown + " of " + selected.length + " matching directory entries. Search and exports include all matches.";
    }
    if (controls) controls.hidden = !windowState.more;
    if (more) more.textContent = "Show " + Math.min(DISPLAY_BATCH, Math.max(0, selected.length - windowState.shown)) + " more projects";
  }
  let mapVersion = 0;
  const buttons = Array.from(document.querySelectorAll(".lc-view button"));
  function loadMapLibrary() {
    if (window.maplibregl) return Promise.resolve();
    if (!loading) loading = new Promise((resolve,reject) => {
      const css = document.createElement("link");
      css.rel = "stylesheet";
      css.href = "https://unpkg.com/maplibre-gl@5.6.2/dist/maplibre-gl.css";
      document.head.appendChild(css);
      const js = document.createElement("script");
      js.src = "https://unpkg.com/maplibre-gl@5.6.2/dist/maplibre-gl.js";
      js.onload = resolve;
      js.onerror = reject;
      document.head.appendChild(js);
    });
    return loading;
  }
  async function renderMap() {
    const version = ++mapVersion;
    if (view !== "map") return;
    const note = el("lc-map-note");
    const points = selected.filter(c => c.dataset.lat && c.dataset.lon);
    note.textContent = points.length + " of " + selected.length + " matching projects have source-reviewed map coordinates. Approximate markers do not identify exact project sites.";
    if (!points.length) {
      markers.forEach(m => m.remove()); markers = [];
      return;
    }
    try {
      await loadMapLibrary();
      if (version !== mapVersion || view !== "map") return;
      const lib = window.maplibregl;
      if (!map) {
        map = new lib.Map({container:"lc-map",style:"https://tiles.openfreemap.org/styles/positron",center:[-84,46],zoom:4});
        map.addControl(new lib.NavigationControl(), "top-right");
        map.on("error", () => { note.textContent = "Map tiles may be unavailable. Project profiles remain accessible in Grid or List view."; });
      }
      map.resize();
      markers.forEach(m => m.remove()); markers = [];
      const bounds = new lib.LngLatBounds();
      points.forEach(c => {
        const point = [Number(c.dataset.lon),Number(c.dataset.lat)];
        const button = document.createElement("button");
        button.type = "button";
        button.className = "lc-map-marker" + (c.dataset.precision === "address" ? "" : " approx");
        button.setAttribute("aria-label",c.dataset.name + " — " + c.dataset.location);
        const panel = document.createElement("div");
        const name = document.createElement("strong");
        name.textContent = c.dataset.name;
        const text = document.createElement("p");
        text.textContent = c.dataset.location + " · " + c.dataset.precision.replaceAll("_"," ");
        const link = document.createElement("a");
        link.href = c.dataset.href; link.textContent = "View project profile";
        panel.append(name,text,link);
        markers.push(new lib.Marker({element:button}).setLngLat(point).setPopup(new lib.Popup({offset:18}).setDOMContent(panel)).addTo(map));
        bounds.extend(point);
      });
      map.fitBounds(bounds,{padding:45,maxZoom:11,duration:0});
    } catch (_) {
      note.textContent = "Map could not load. Use Grid or List to view all matching projects.";
    }
  }
  function render() {
    const [search,industry,location,stage,sort] = ["lc-search","lc-industry","lc-location","lc-stage","lc-sort"].map(id => el(id)?.value || "");
    const [supplier,commercial,recency,contact] = ["lc-supplier","lc-commercial","lc-recency","lc-contact"].map(id => el(id)?.value || "");
    const [market,investment,depth] = ["lc-region","lc-investment","lc-depth"].map(id => el(id)?.value || "");
    const contactRole = el("lc-contact-role")?.value || "";
    const signature = JSON.stringify([...inputs.map(i => i.value), Boolean(el("lc-saved-only")?.checked)]);
    if (signature !== filterSignature) { displayLimit = DISPLAY_BATCH; filterSignature = signature; }
    const now = Date.now();
    const query = normalize(search);
    const words = query.split(/\s+/).filter(Boolean);
    const relevance = c => !query ? 0 : (normalize(c.dataset.projectId) === query || normalize(c.dataset.dossierId) === query) ? 4 : titleText(c) === query ? 3 : titleText(c).includes(query) ? 2 : words.every(w => titleText(c).includes(w)) ? 1 : 0;
    selected = cards.filter(c => {
      const d=c.dataset;
      const publishedAt = Date.parse(d.publicationAt);
      const recentMatch = !recency || (Number.isFinite(publishedAt) && publishedAt <= now && now - publishedAt <= Number(recency)*86400000);
      return (!el("lc-saved-only")?.checked||saved.has(profileKey(c)))&&(!industry||d.industry===industry||d.dossierIndustry===industry)&&(!location||d.location===location)&&(!stage||(stage==="Detailed research"?d.detailed==="true":d.stage===stage))&&(!supplier||(d.supplier||"").split("|").includes(supplier))&&(!commercial||d.commercial===commercial||(d.commercialTopics||"").split("|").includes(commercial))&&(!contact||d.contact===contact)&&(!contactRole||(d.contactRoles||"").split("|").includes(contactRole))&&recentMatch&&matchesCommercialFilters(d,market,investment,depth)&&words.every(w=>searchable.get(c).includes(w));
    });
    const active = c => fresh(c.dataset.publicationKind,c.dataset.publicationAt,now);
    cards.forEach(c => {
      const existing = c.querySelector(".lc-fresh-badge");
      if (active(c) && !existing) c.querySelector(".lc-card-top").append(badge(c.dataset.publicationKind));
      if (!active(c) && existing) existing.remove();
    });
    const cmp = (a,b) => {
      const af = active(a), bf = active(b);
      return relevance(b)-relevance(a) || Number(bf)-Number(af) ||
        (af && bf ? Date.parse(b.dataset.publicationAt)-Date.parse(a.dataset.publicationAt) : 0) ||
        b.dataset.date.localeCompare(a.dataset.date);
    };
    selected.sort((a,b)=> (query ? relevance(b)-relevance(a) : 0) || (sort==="value" ? Number(b.dataset.value)-Number(a.dataset.value)||cmp(a,b) : sort==="name" ? a.dataset.name.localeCompare(b.dataset.name)||cmp(a,b) : cmp(a,b)));
    const visible = new Set(selected);
    cards.forEach(c=>{c.hidden=!visible.has(c);});
    // Avoid reparenting all cards on every timer tick when ordering is unchanged.
    if (selected.length !== previousOrder.length || selected.some((c,i)=>c!==previousOrder[i])) {
      const fragment = document.createDocumentFragment();
      selected.forEach(c=>fragment.appendChild(c));
      grid.appendChild(fragment);
      previousOrder = selected.slice();
    }
    applyDisplayWindow();
    const publishedCards = selected.filter(c=>c.dataset.kind==="published");
    const published = publishedCards.reduce((count,c)=>count + (c.dataset.researchRecordCount==="2" ? 2 : 1),0);
    const tracked = selected.filter(c=>c.dataset.kind==="tracking").length;
    const dossiers = selected.filter(c=>c.dataset.detailed==="true").length;
    el("lc-count").textContent = selected.length + " matching research entries";
    if (el("lc-result-breakdown")) el("lc-result-breakdown").textContent = published + " published research records match · " + dossiers + " with detailed research · " + publishedCards.length + " published directory entries · " + tracked + " tracking only";
    el("lc-empty").hidden=selected.length!==0;
    grid.hidden=view==="map";
    grid.classList.toggle("lc-list",view==="list");
    el("lc-map-wrap").hidden=view!=="map";
    buttons.forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.view===view)));
    renderMap();
  }
  const loadMore = el("lc-load-more");
  if (loadMore) loadMore.addEventListener("click", () => {
    const next = selected[displayLimit];
    displayLimit += DISPLAY_BATCH;
    applyDisplayWindow();
    // Keep keyboard focus in the newly revealed results, even when the last batch hides the button.
    if (next) {
      const target = next.querySelector("h3 a, a.lc-action");
      if (target) target.focus();
      else { next.tabIndex = -1; next.focus(); }
    }
  });
  inputs.forEach(i=>i.addEventListener(i.type==="search"?"input":"change",render));
  const searchInput = el("lc-search");
  searchInput.addEventListener("change",render);
  searchInput.addEventListener("search",render);
  searchInput.addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();render();}});
  const applySearch = el("lc-apply-search");
  if(applySearch) applySearch.addEventListener("click",()=>{view="grid";render();});
  buttons.forEach(b=>b.addEventListener("click",()=>{view=b.dataset.view;render();}));
  el("lc-reset").addEventListener("click",()=>{inputs.forEach(i=>i.value=i.id==="lc-sort"?"recent":"");if(el("lc-saved-only"))el("lc-saved-only").checked=false;render();});
  render();
  setInterval(() => { if (view !== "map") render(); }, 60000);
})();
