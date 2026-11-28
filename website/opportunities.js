/* Public records are read-only. No visitor analytics or personal data collection. */
(function () {
  "use strict";

  var state = { records: [], lane: "all", city: "all", query: "", sort: "recent", loaded: false, map: null, markerLayer: null, markersById: {}, markersById: {} };
  var byId = function (id) { return document.getElementById(id); };

  function torontoToday() {
    // Date boundaries follow the business's Ontario calendar, not UTC.
    var bits = new Intl.DateTimeFormat("en-CA", {
      timeZone: "America/Toronto", year: "numeric", month: "2-digit", day: "2-digit"
    }).formatToParts(new Date());
    var part = function (name) {
      var value = bits.filter(function (item) { return item.type === name; })[0];
      return value ? value.value : "";
    };
    return part("year") + "-" + part("month") + "-" + part("day");
  }
  function dayNumber(date) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date || "")) return NaN;
    var value = Date.parse(date + "T00:00:00Z");
    return Number.isFinite(value) ? Math.floor(value / 86400000) : NaN;
  }
  function pretty(date, short) {
    var parts = (date || "").split("-");
    if (parts.length !== 3) return "Date unavailable";
    var val = new Date(Date.UTC(+parts[0], +parts[1] - 1, +parts[2]));
    if (isNaN(val.getTime())) return "Date unavailable";
    return new Intl.DateTimeFormat("en-CA", {
      timeZone: "UTC", month: "short", day: "numeric",
      year: short ? undefined : "numeric"
    }).format(val);
  }
  function validUrl(raw) {
    try {
      var url = new URL(raw);
      return url.protocol === "https:" && !!url.hostname &&
        !url.username && !url.password && raw.length < 1600;
    } catch (_) { return false; }
  }
  function textEl(tag, cls, text) {
    var element = document.createElement(tag);
    if (cls) element.className = cls;
    element.textContent = text == null ? "" : String(text);
    return element;
  }
  function current(record, today) {
    var n = dayNumber(record.source_date);
    var delta = dayNumber(today) - n;
    return Number.isFinite(delta) && delta >= 0 && delta <= 4;
  }
  function normalized(record, today) {
    if (!record || typeof record !== "object") return null;
    if (record.approved_for_publication !== true || record.rights_checked !== true ||
        record.source_checked !== true) return null;
    if (!current(record, today) || !validUrl(record.source_url)) return null;
    if (record.lane !== "industrial_equipment" && record.lane !== "commercial_development") return null;
    if (typeof record.city !== "string" || !record.city.trim() ||
        typeof record.title !== "string" || !record.title.trim() ||
        typeof record.scope !== "string" || !record.scope.trim()) return null;
    return record;
  }
  function showWindow(today) {
    var end = dayNumber(today);
    var begin = new Date((end - 4) * 86400000).toISOString().slice(0, 10);
    byId("window-label").textContent = pretty(begin, true) + " — " + pretty(today, false);
  }
  function makeCard(rec) {
    var card = textEl("article", "op-card " + rec.lane, "");
    card.dataset.recordId = rec.id || "";
    card.setAttribute("tabindex", "-1");
    var top = textEl("div", "op-card-top", "");
    var laneName = rec.lane === "industrial_equipment" ? "Industrial & equipment" : "Commercial development";
    top.appendChild(textEl("span", "op-card-lane " + rec.lane, laneName));
    top.appendChild(textEl("span", "op-card-date", pretty(rec.source_date, false)));
    card.appendChild(top);

    var body = textEl("div", "op-card-content", "");
    body.appendChild(textEl("div", "op-card-city", rec.city));
    body.appendChild(textEl("h3", "", rec.title));
    body.appendChild(textEl("p", "op-card-scope", rec.scope));
    var tags = textEl("div", "op-card-tags", "");
    tags.appendChild(textEl("span", "", rec.bid_deadline ? "Public solicitation" : "Research candidate"));
    if (rec.stage) tags.appendChild(textEl("span", "", String(rec.stage).slice(0, 65)));
    if (!rec.bid_deadline && rec.first_publication_verified !== true) {
      tags.appendChild(textEl("span", "unverified", "First publication unverified"));
    }
    if (!rec.bid_deadline && rec.open_supplier_package_verified !== true) {
      tags.appendChild(textEl("span", "unverified", "Supplier availability unknown"));
    }
    body.appendChild(tags);
    var additional = "Source date basis: " + (rec.date_basis || "Unspecified source date");
    if (rec.company) additional += " · Organization mentioned: " + rec.company;
    body.appendChild(textEl("p", "op-card-more", additional));
    if (rec.public_contact || rec.bid_deadline) {
      if (rec.address) body.appendChild(textEl("p", "op-card-more", "Site: " + rec.address));
      if (rec.bid_deadline) body.appendChild(textEl("p", "op-card-more", "Bid deadline: " + rec.bid_deadline));
      if (rec.public_contact && validUrl(rec.contact_source_url)) {
        var contact = textEl("p", "op-card-more", "Public contact: " + rec.public_contact + " ");
        var reference = textEl("a", "", "Contact source");
        reference.href = rec.contact_source_url;
        reference.target = "_blank";
        reference.rel = "noopener noreferrer";
        contact.appendChild(reference);
        body.appendChild(contact);
      }
    }
    if (rec.supplier_follow_up) {
      body.appendChild(textEl("p", "op-card-more", "Supplier follow-up: " + rec.supplier_follow_up));
    }
    var sizing = [];
    if (Number.isFinite(Number(rec.project_value_cad))) {
      sizing.push(["Published project cost", "CAD $" + Number(rec.project_value_cad).toLocaleString("en-CA")]);
      if (rec.project_value_basis) sizing.push(["Cost basis", rec.project_value_basis]);
    }
    if (Number.isFinite(Number(rec.construction_cost_estimate_cad))) {
      sizing.push(["Estimated construction cost", "CAD $" + Number(rec.construction_cost_estimate_cad).toLocaleString("en-CA")]);
      if (rec.construction_cost_basis) sizing.push(["Estimate basis", rec.construction_cost_basis]);
    }
    if (Number.isFinite(Number(rec.project_area_sqft_min))) sizing.push(["Reported project area", Number(rec.project_area_sqft_min).toLocaleString("en-CA") + "+ sq. ft."]);
    if (Number.isFinite(Number(rec.building_area_sqm))) sizing.push(["Building area", Number(rec.building_area_sqm).toLocaleString("en-CA") + " m²"]);
    if (Number.isFinite(Number(rec.design_capacity_lpd))) sizing.push(["Design flow", Number(rec.design_capacity_lpd).toLocaleString("en-CA") + " L/day"]);
    if (Number.isFinite(Number(rec.dwelling_units))) sizing.push(["Residential units", Number(rec.dwelling_units).toLocaleString("en-CA")]);
    if (Number.isFinite(Number(rec.commercial_area_sqm))) sizing.push(["Commercial floor area", Number(rec.commercial_area_sqm).toLocaleString("en-CA") + " m²"]);
    if (rec.equipment_quantity_summary) sizing.push(["Equipment / quantity signal", rec.equipment_quantity_summary]);
    if (sizing.length || rec.procurement_value_status) {
      var panel = textEl("div", "op-commercial-intel", "");
      panel.appendChild(textEl("strong", "op-commercial-intel-title", "Commercial sizing & supplier signals"));
      sizing.forEach(function (item) {
        var line = textEl("p", "op-commercial-intel-line", "");
        line.appendChild(textEl("b", "", item[0] + ": "));
        line.appendChild(textEl("span", "", item[1]));
        panel.appendChild(line);
      });
      panel.appendChild(textEl("p", "op-commercial-intel-caveat",
        "Supplier-addressable procurement value: " + (rec.procurement_value_status || "Not established in the reviewed public source") + ". Project cost, permit estimates and capacity are not supplier spend."));
      body.appendChild(panel);
    }
    if (Number.isFinite(Number(rec.map_latitude)) && Number.isFinite(Number(rec.map_longitude))) {
      var mapJump = textEl("button", "op-map-jump", "Show on map");
      mapJump.type = "button";
      mapJump.addEventListener("click", function () { focusMapRecord(rec); });
      body.appendChild(mapJump);
    }
    card.appendChild(body);

    var bottom = textEl("div", "op-card-bottom", "");
    var link = textEl("a", "", "Inspect original source ↗");
    link.href = rec.source_url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.setAttribute("aria-label", "Inspect original source for " + rec.title);
    bottom.appendChild(link);
    bottom.appendChild(textEl("span", "op-card-id", rec.source_project_id || "Research record"));
    card.appendChild(bottom);
    return card;
  }
  function setEmpty(empty, filtered) {
    byId("op-empty").hidden = !empty;
    if (!empty) return;
    byId("op-empty-title").textContent = filtered ?
      "Nothing matches those filters" : "No approved public records in this five-day window";
    byId("op-empty-description").textContent = filtered ?
      "Try changing the municipality, category or search terms. The underlying public feed may have fewer reviewed records than the private research queue." :
      "Only manually approved, source-checked records are published. A quiet or unpublished day is not evidence that no projects exist.";
  }
  function render() {
    if (!state.loaded) return;
    var count = state.records.length;
    var term = state.query.trim().toLocaleLowerCase();
    var filtered = state.records.filter(function (rec) {
      if (state.lane !== "all" && state.lane !== rec.lane) return false;
      if (state.city !== "all" && state.city !== rec.city) return false;
      if (!term) return true;
      return [rec.title, rec.scope, rec.city, rec.company,
        rec.source_project_id, rec.stage, rec.address, rec.supplier_follow_up]
        .join(" ").toLocaleLowerCase().includes(term);
    });
    filtered.sort(function (a, b) {
      if (state.sort === "city") {
        return a.city.localeCompare(b.city) || b.source_date.localeCompare(a.source_date);
      }
      return b.source_date.localeCompare(a.source_date) || a.city.localeCompare(b.city);
    });
    renderMap(filtered);
    var target = byId("op-results");
    target.replaceChildren();
    var fragment = document.createDocumentFragment();
    filtered.forEach(function (rec) { fragment.appendChild(makeCard(rec)); });
    target.appendChild(fragment);
    target.setAttribute("aria-busy", "false");
    var filteredMode = state.lane !== "all" || state.city !== "all" || !!term;
    setEmpty(filtered.length === 0, count > 0 && filteredMode);
    byId("op-result-count").textContent = filtered.length + " of " + count + " approved records shown";
  }
  function focusMapRecord(rec) {
    if (!state.map || !state.markersById[rec.id]) return;
    var marker = state.markersById[rec.id];
    byId("opportunity-map").scrollIntoView({ behavior: "smooth", block: "center" });
    state.markerLayer.zoomToShowLayer(marker, function () {
      state.map.setView(marker.getLatLng(), Math.max(state.map.getZoom(), 13), { animate: true });
      marker.openPopup();
    });
  }

  function mapPopup(rec) {
    var box = textEl("div", "op-map-popup", "");
    box.appendChild(textEl("span", "op-map-popup-type", rec.lane === "industrial_equipment" ? "INDUSTRIAL & EQUIPMENT" : "COMMERCIAL DEVELOPMENT"));
    box.appendChild(textEl("strong", "", rec.title));
    if (rec.company) box.appendChild(textEl("span", "", rec.company));
    if (rec.address) box.appendChild(textEl("span", "op-map-popup-address", "Site / address: " + rec.address));
    if (rec.scope) box.appendChild(textEl("p", "", rec.scope));
    var popupSizing = [];
    if (Number.isFinite(Number(rec.project_value_cad))) popupSizing.push("Published project cost: CAD $" + Number(rec.project_value_cad).toLocaleString("en-CA"));
    if (Number.isFinite(Number(rec.construction_cost_estimate_cad))) popupSizing.push("Permit construction estimate: CAD $" + Number(rec.construction_cost_estimate_cad).toLocaleString("en-CA"));
    if (Number.isFinite(Number(rec.project_area_sqft_min))) popupSizing.push("Reported area: " + Number(rec.project_area_sqft_min).toLocaleString("en-CA") + "+ sq. ft.");
    if (Number.isFinite(Number(rec.building_area_sqm))) popupSizing.push("Building area: " + Number(rec.building_area_sqm).toLocaleString("en-CA") + " m²");
    if (Number.isFinite(Number(rec.design_capacity_lpd))) popupSizing.push("Design flow: " + Number(rec.design_capacity_lpd).toLocaleString("en-CA") + " L/day");
    if (popupSizing.length) box.appendChild(textEl("p", "op-map-popup-metrics", popupSizing.join(" · ")));
    if (rec.stage) box.appendChild(textEl("span", "", "Stage: " + rec.stage));
    if (rec.bid_deadline) box.appendChild(textEl("span", "", "Bid deadline: " + rec.bid_deadline));
    if (rec.public_contact) {
      box.appendChild(textEl("p", "op-map-popup-contact", "Public contact: " + rec.public_contact));
      if (validUrl(rec.contact_source_url)) {
        var contactSource = document.createElement("a");
        contactSource.href = rec.contact_source_url;
        contactSource.target = "_blank";
        contactSource.rel = "noopener noreferrer";
        contactSource.textContent = "Verify contact";
        box.appendChild(contactSource);
      }
    }
    box.appendChild(textEl("span", "op-map-popup-precision", rec.map_precision === "address" ? "Address-level location" : (rec.map_note || "Approximate municipal-area pin; not an exact building coordinate.")));
    var actions = textEl("div", "op-map-popup-actions", "");
    var source = document.createElement("a");
    source.href = rec.source_url;
    source.target = "_blank";
    source.rel = "noopener noreferrer";
    source.textContent = "Original evidence";
    actions.appendChild(source);
    var view = document.createElement("button");
    view.type = "button";
    view.textContent = "View full listing";
    view.addEventListener("click", function () {
      var cards = Array.from(document.querySelectorAll(".op-card[data-record-id]"));
      var card = cards.find(function (item) { return item.dataset.recordId === String(rec.id || ""); });
      if (card) { card.scrollIntoView({ behavior: "smooth", block: "center" }); card.focus({ preventScroll: true }); }
    });
    actions.appendChild(view);
    box.appendChild(actions);
    return box;
  }

  function initializeMap() {
    var mapNode = byId("opportunity-map");
    if (!mapNode) return;
    if (!window.L || !window.L.markerClusterGroup) {
      byId("map-status").textContent = "The map library could not load. Use the opportunity list below.";
      return;
    }
    state.map = window.L.map(mapNode, {
      scrollWheelZoom: false,
      zoomControl: true
    }).setView([45.1, -79.2], 6);
    window.L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap contributors</a>'
    }).addTo(state.map);
    state.markerLayer = window.L.markerClusterGroup({
      showCoverageOnHover: false,
      spiderfyOnMaxZoom: true,
      maxClusterRadius: 48
    });
    state.map.addLayer(state.markerLayer);
  }

  function renderMap(records) {
    if (!state.map || !state.markerLayer) return;
    state.markerLayer.clearLayers();
    state.markersById = {};
    var points = records.filter(function (rec) {
      return Number.isFinite(Number(rec.map_latitude)) &&
        Number.isFinite(Number(rec.map_longitude)) &&
        Number(rec.map_latitude) >= 41 && Number(rec.map_latitude) <= 57 &&
        Number(rec.map_longitude) >= -96 && Number(rec.map_longitude) <= -74;
    });
    points.forEach(function (rec) {
      var industrial = rec.lane === "industrial_equipment";
      var marker = window.L.marker(
        [Number(rec.map_latitude), Number(rec.map_longitude)],
        {
          icon: window.L.divIcon({
            className: "op-map-marker-shell",
            html: '<span class="op-map-pin ' + (industrial ? "industrial" : "commercial") + '" aria-hidden="true"></span>',
            iconSize: [22, 22],
            iconAnchor: [11, 11]
          }),
          title: rec.title
        }
      );
      marker.bindPopup(mapPopup(rec), { maxWidth: 330, minWidth: 240 });
      state.markerLayer.addLayer(marker);
      state.markersById[rec.id] = marker;
    });
    var exactCount = points.filter(function (rec) { return rec.map_precision === "address"; }).length;
    var approximateCount = points.length - exactCount;
    byId("map-status").textContent = points.length + " mapped opportunities · " +
      exactCount + " address-level · " + approximateCount + " approximate municipal pins" +
      (records.length - points.length ? " · " + (records.length - points.length) + " not mapped due to insufficient location detail" : "") +
      ". Pin precision is stated in each popup.";
    if (points.length) {
      var bounds = state.markerLayer.getBounds();
      if (bounds.isValid()) state.map.fitBounds(bounds.pad(0.12), { maxZoom: 10 });
    } else {
      state.map.setView([45.1, -79.2], 6);
    }
    window.setTimeout(function () { state.map.invalidateSize(); }, 80);
  }

  function initialize(records, published, today) {
    state.records = records;
    state.loaded = true;
    initializeMap();
    byId("metric-total").textContent = String(records.length);
    byId("metric-industrial").textContent = String(records.filter(function (r) { return r.lane === "industrial_equipment"; }).length);
    byId("metric-commercial").textContent = String(records.filter(function (r) { return r.lane === "commercial_development"; }).length);
    var cities = Array.from(new Set(records.map(function (r) { return r.city; }))).sort();
    byId("metric-cities").textContent = String(cities.length);
    byId("tab-all-count").textContent = String(records.length);
    var select = byId("op-city");
    cities.forEach(function (city) {
      var opt = document.createElement("option");
      opt.value = city;
      opt.textContent = city;
      select.appendChild(opt);
    });
    byId("publication-status").textContent = published ?
      "Editorial update: " + pretty(published, false) : "Awaiting first approved briefing";
    render();
  }

  var today = torontoToday();
  showWindow(today);
  byId("year").textContent = String(new Date().getFullYear());

  document.querySelectorAll(".op-tab").forEach(function (button) {
    button.addEventListener("click", function () {
      state.lane = button.dataset.lane;
      document.querySelectorAll(".op-tab").forEach(function (other) {
        var active = other === button;
        other.classList.toggle("active", active);
        other.setAttribute("aria-pressed", String(active));
      });
      render();
    });
  });
  byId("op-search-input").addEventListener("input", function (e) {
    state.query = e.target.value;
    render();
  });
  byId("op-city").addEventListener("change", function (e) {
    state.city = e.target.value;
    render();
  });
  byId("op-sort").addEventListener("change", function (e) {
    state.sort = e.target.value;
    render();
  });
  byId("op-clear").addEventListener("click", function () {
    state.lane = "all"; state.city = "all"; state.query = ""; state.sort = "recent";
    byId("op-search-input").value = "";
    byId("op-city").value = "all";
    byId("op-sort").value = "recent";
    document.querySelectorAll(".op-tab").forEach(function (button) {
      var active = button.dataset.lane === "all";
      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", String(active));
    });
    render();
  });

  fetch("./data/opportunities.json", { cache: "no-store" })
    .then(function (response) {
      if (!response.ok) throw Error("Publication file unavailable");
      return response.json();
    })
    .then(function (payload) {
      var list = Array.isArray(payload.records) ? payload.records : [];
      var seen = new Set();
      var items = list.map(function (r) { return normalized(r, today); })
        .filter(Boolean).filter(function (r) {
          var id = String(r.id || r.lane + ":" + r.city + ":" + r.source_project_id);
          if (seen.has(id)) return false;
          seen.add(id);
          return true;
        });
      initialize(items, payload.published_on || "", today);
    })
    .catch(function () {
      initialize([], "", today);
      byId("publication-status").textContent = "No public briefing available";
    });
})();
