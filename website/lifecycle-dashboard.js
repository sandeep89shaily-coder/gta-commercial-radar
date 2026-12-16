/* Filter approved server-rendered project cards; no tracking or data submission. */
(function () {
  "use strict";
  const el = id => document.getElementById(id);
  const FRESH_MS = 72 * 60 * 60 * 1000;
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
          const rows = events.filter(e => fresh(e.kind,e.published_at,now))
            .sort((a,b) => Date.parse(b.published_at)-Date.parse(a.published_at));
          const list = el("lc-home-list");
          list.replaceChildren();
          rows.forEach(e => {
            const card = document.createElement("article");
            card.className = "lc-home-card";
            const title = document.createElement("h3");
            const link = document.createElement("a");
            link.href = e.href; link.textContent = e.company;
            title.append(badge(e.kind), document.createTextNode(" "), link);
            const summary = document.createElement("p");
            summary.textContent = e.summary;
            const time = document.createElement("time");
            time.dateTime = e.published_at;
            time.textContent = "Published " + new Date(e.published_at).toLocaleDateString("en-CA",{timeZone:"America/Toronto"});
            card.append(title,summary,time); list.append(card);
          });
          home.hidden = rows.length === 0;
        }
        renderHome();
        setInterval(renderHome, 60000);
      }).catch(() => { home.hidden = true; });
  }
  const grid = el("lc-cards");
  if (!grid) return;
  const cards = Array.from(grid.querySelectorAll(".lc-card"));
  const inputs = ["lc-search","lc-industry","lc-location","lc-stage","lc-sort","lc-supplier","lc-commercial","lc-recency","lc-contact"].map(el).filter(Boolean);
  const normalize = value => String(value || "").normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g," ").trim();
  const searchable = new Map(cards.map(c => [c, normalize([c.dataset.projectId,c.dataset.name,c.dataset.search,c.textContent].join(" "))]));
  const titleText = c => normalize(c.querySelector("h3")?.textContent || c.dataset.name);
  let view = "grid", map = null, markers = [], loading = null, selected = cards.slice();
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
    const now = Date.now();
    const query = normalize(search);
    const words = query.split(/\s+/).filter(Boolean);
    const relevance = c => !query ? 0 : (normalize(c.dataset.projectId) === query || normalize(c.dataset.dossierId) === query) ? 4 : titleText(c) === query ? 3 : titleText(c).includes(query) ? 2 : words.every(w => titleText(c).includes(w)) ? 1 : 0;
    selected = cards.filter(c => {
      const d=c.dataset;
      const publishedAt = Date.parse(d.publicationAt);
      const recentMatch = !recency || (Number.isFinite(publishedAt) && publishedAt <= now && now - publishedAt <= Number(recency)*86400000);
      return (!industry||d.industry===industry||d.dossierIndustry===industry)&&(!location||d.location===location)&&(!stage||(stage==="Detailed research"?d.detailed==="true":d.stage===stage))&&(!supplier||(d.supplier||"").split("|").includes(supplier))&&(!commercial||d.commercial===commercial)&&(!contact||d.contact===contact)&&recentMatch&&words.every(w=>searchable.get(c).includes(w));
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
    selected.forEach(c=>grid.appendChild(c));
    const publishedCards = selected.filter(c=>c.dataset.kind==="published");
    const published = publishedCards.reduce((count,c)=>count + (c.dataset.researchRecordCount==="2" ? 2 : 1),0);
    const tracked = selected.filter(c=>c.dataset.kind==="tracking").length;
    const dossiers = selected.filter(c=>c.dataset.detailed==="true").length;
    el("lc-count").textContent = published + " published research records match · " + dossiers + " with detailed research · " + publishedCards.length + " published directory entries · " + tracked + " tracking only";
    el("lc-empty").hidden=selected.length!==0;
    grid.hidden=view==="map";
    grid.classList.toggle("lc-list",view==="list");
    el("lc-map-wrap").hidden=view!=="map";
    buttons.forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.view===view)));
    renderMap();
  }
  inputs.forEach(i=>i.addEventListener(i.type==="search"?"input":"change",render));
  const searchInput = el("lc-search");
  searchInput.addEventListener("change",render);
  searchInput.addEventListener("search",render);
  searchInput.addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();render();}});
  const applySearch = el("lc-apply-search");
  if(applySearch) applySearch.addEventListener("click",()=>{view="grid";render();});
  buttons.forEach(b=>b.addEventListener("click",()=>{view=b.dataset.view;render();}));
  el("lc-reset").addEventListener("click",()=>{inputs.forEach(i=>i.value=i.id==="lc-sort"?"recent":"");render();});
  render();
  setInterval(() => { if (view !== "map") render(); }, 60000);
})();
