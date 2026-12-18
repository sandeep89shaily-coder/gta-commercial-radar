/* Public records are read-only. No visitor analytics or personal data collection. */
(function () {
  "use strict";

  var state = { records: [], lane: "all", city: "all", query: "", sort: "recent", loaded: false, map: null, mapLoaded: false, mapRecords: [], markersById: {}, photos: {} };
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
    return Number.isFinite(value) && new Date(value).toISOString().slice(0, 10) === date ? Math.floor(value / 86400000) : NaN;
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
    var age = dayNumber(today) - dayNumber(record.source_date);
    if (!Number.isFinite(age) || age < 0 || !validUrl(record.source_url)) return null;
    if (/^(?:cancelled|canceled|withdrawn|closed|completed|inactive)\b/i.test(record.stage || "")) return null;
    if (record.bid_deadline) {
      var iso = /^(\d{4}-\d{2}-\d{2})\b/.exec(record.bid_deadline);
      var human = /^([A-Za-z]+) (\d{1,2}), (\d{4})\b/.exec(record.bid_deadline);
      var months = "january february march april may june july august september october november december".split(" ");
      var due = iso ? iso[1] : human && months.includes(human[1].toLowerCase()) ? human[3] + "-" + String(months.indexOf(human[1].toLowerCase()) + 1).padStart(2,"0") + "-" + human[2].padStart(2,"0") : "";
      if (!(dayNumber(due) > dayNumber(today))) return null;
    }
    if (record.lane !== "industrial_equipment" && record.lane !== "commercial_development") return null;
    if (typeof record.city !== "string" || !record.city.trim() ||
        typeof record.title !== "string" || !record.title.trim() ||
        typeof record.scope !== "string" || !record.scope.trim()) return null;
    return record;
  }
  function selectRecords(list, today, minimum) {
    var seen = new Set();
    var eligible = list.map(function (r) { return normalized(r, today); }).filter(Boolean)
      .sort(function (a,b) { return b.source_date.localeCompare(a.source_date); })
      .filter(function (r) {
        var id = String(r.id || r.lane + ":" + r.city + ":" + r.source_project_id);
        if (seen.has(id)) return false;
        seen.add(id); return true;
      });
    var fresh = eligible.filter(function (r) { return current(r, today); });
    var older = eligible.filter(function (r) { return !current(r, today); });
    return fresh.concat(older.slice(0, Math.max(0, minimum - fresh.length)));
  }
  function selectLiveRecords(list, today, minimum) {
    return selectRecords(list.filter(function (r) {
      return r && r.bid_deadline && /^(?:open|restricted)\b/i.test(r.stage || "");
    }), today, minimum);
  }
  function showWindow(today, records) {
    var end = dayNumber(today);
    var begin = new Date((end - 4) * 86400000).toISOString().slice(0, 10);
    var older = (records || []).filter(function (r) { return !current(r, today); });
    if (older.length) begin = older[older.length - 1].source_date;
    byId("window-label").textContent = pretty(begin, true) + " — " + pretty(today, false) +
      (older.length ? " · " + older.length + " older procurement notices retained" : "");
  }
  function photoFigure(rec) {
    var photo = state.photos[rec.id];
    if (!photo || !/^\/project-images\/[a-z0-9-]+\.jpg$/.test(photo.path || "") ||
        !validUrl(photo.source) || !validUrl(photo.license) || typeof photo.caption !== "string" ||
        typeof photo.credit !== "string" || typeof photo.license_label !== "string") return null;
    var figure = textEl("figure", "op-context-photo", "");
    var img = document.createElement("img");
    img.src = photo.path; img.alt = photo.caption; img.loading = "lazy"; img.decoding = "async";
    img.width = Number(photo.width) || 960; img.height = Number(photo.height) || 640;
    img.addEventListener("error", function () { figure.remove(); }, {once:true});
    var caption = textEl("figcaption", "", photo.caption + " · ");
    var source = textEl("a", "", photo.credit);
    source.href = photo.source; source.rel = "noopener noreferrer";
    var license = textEl("a", "", photo.license_label);
    license.href = photo.license; license.rel = "noopener noreferrer";
    caption.append(source, document.createTextNode(" · "), license, document.createTextNode(" · resized"));
    figure.append(img, caption);
    return figure;
  }
  function makeCard(rec) {
    var card = textEl("article", "op-card " + rec.lane, "");
    card.dataset.recordId = rec.id || "";
    card.setAttribute("tabindex", "-1");
    var top = textEl("div", "op-card-top", "");
    var laneName = rec.lane === "industrial_equipment" ? "Industrial & equipment" : "Commercial development";
    top.appendChild(textEl("span", "op-card-lane " + rec.lane, laneName));
    top.appendChild(textEl("span", "op-card-date", pretty(rec.source_date, false) + (current(rec, today) ? "" : " · Older research")));
    card.appendChild(top);

    var body = textEl("div", "op-card-content", "");
    body.appendChild(textEl("div", "op-card-city", rec.city));
    body.appendChild(textEl("h3", "", rec.title));
    var photo = photoFigure(rec);
    if (photo) body.appendChild(photo);
    if (rec.bid_deadline) {
      body.appendChild(textEl("p", "op-card-scope", "Bid deadline: " + rec.bid_deadline));
      if (rec.stage) body.appendChild(textEl("p", "op-card-scope", rec.stage));
      var attendance = String(rec.scope || "").split(/(?<=[.!?])\s+(?=[A-Z])/).filter(function (sentence) {
        return /site[- ]visit|site meeting|meeting conditions/i.test(sentence);
      });
      if (attendance.length) body.appendChild(textEl("p", "op-card-scope", "Site attendance: " + attendance.join(" ")));
      var notice = textEl("a", "", "Open issuer notice and addenda");
      notice.href = rec.source_url;
      body.appendChild(notice);
    }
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
    if (rec.address) body.appendChild(textEl("p", "op-card-more", "Site: " + rec.address));
    if (rec.public_contact || rec.bid_deadline) {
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
    if (!rec.public_contact) body.appendChild(textEl("p", "op-card-more", "Public project contact: not independently established."));
    if (rec.address && rec.city && !Number.isFinite(rec.map_latitude)) {
      var addressLink = textEl("a", "op-card-more", "Find listed address on map ↗");
      addressLink.href = "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(rec.address + ", " + rec.city + ", Ontario, Canada");
      addressLink.target = "_blank";
      addressLink.rel = "noopener noreferrer";
      body.appendChild(addressLink);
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
      "Nothing matches those filters" : "No approved public records available";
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
      return b.source_date.localeCompare(a.source_date);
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
    byId("op-result-count").textContent = filtered.length + " of " + count + " procurement notices shown";
  }
  function focusMapRecord(rec) {
    if (!rec || !Number.isFinite(Number(rec.map_latitude)) || !Number.isFinite(Number(rec.map_longitude))) return;
    if (!state.map || !state.mapLoaded) {
      var fallback = byId("opportunity-map");
      if (fallback) {
        fallback.scrollIntoView({ behavior: "smooth", block: "center" });
        var link = Array.from(fallback.querySelectorAll("a[data-record-id]")).find(function (a) { return a.dataset.recordId === String(rec.id); });
        if (link) link.focus();
      }
      return;
    }
    byId("opportunity-map").scrollIntoView({ behavior: "smooth", block: "center" });
    var showPopup = function () {
      var node = mapPopup(rec);
      new maplibregl.Popup({ closeButton: true, closeOnClick: true, maxWidth: "350px", offset: 14 })
        .setLngLat([Number(rec.map_longitude), Number(rec.map_latitude)])
        .setDOMContent(node).addTo(state.map);
    };
    state.map.once("moveend", showPopup);
    state.map.flyTo({ center: [Number(rec.map_longitude), Number(rec.map_latitude)], zoom: rec.map_precision === "address" ? 15 : rec.map_precision === "site_vicinity" ? 12 : 9, speed: 0.9 });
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
    if (rec.equipment_quantity_summary) popupSizing.push("Equipment: " + rec.equipment_quantity_summary);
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
    box.appendChild(textEl("span", "op-map-popup-precision",
      (rec.map_precision === "address" ? "Address / facility-level: " : rec.map_precision === "site_vicinity" ? "Approximate site vicinity: " : "Municipal approximation: ") +
      (rec.map_note || "Not a surveyed building coordinate.")));
    if (validUrl(rec.map_source_url)) {
      var locationSource = document.createElement("a");
      locationSource.href = rec.map_source_url;
      locationSource.target = "_blank";
      locationSource.rel = "noopener noreferrer";
      locationSource.textContent = "Location evidence";
      box.appendChild(locationSource);
    }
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

  function mapGeoJson(records) {
    var points = records.filter(function (rec) {
      return Number.isFinite(Number(rec.map_latitude)) &&
        Number.isFinite(Number(rec.map_longitude)) &&
        Number(rec.map_latitude) >= 41 && Number(rec.map_latitude) <= 57 &&
        Number(rec.map_longitude) >= -96 && Number(rec.map_longitude) <= -74;
    });
    return {
      type: "FeatureCollection",
      features: points.map(function (rec) {
        return {
          type: "Feature",
          id: String(rec.id),
          geometry: { type: "Point", coordinates: [Number(rec.map_longitude), Number(rec.map_latitude)] },
          properties: {
            id: String(rec.id),
            lane: rec.lane,
            precision: rec.map_precision || "municipality",
            title: rec.title
          }
        };
      })
    };
  }

  function updateMapStatus(records, renderedCount) {
    var points = mapGeoJson(records).features;
    var exactCount = points.filter(function (f) { return f.properties.precision === "address"; }).length;
    var siteCount = points.filter(function (f) { return f.properties.precision === "site_vicinity"; }).length;
    var approximateCount = points.length - exactCount - siteCount;
    byId("map-status").textContent = (renderedCount === points.length ? points.length + " of " + records.length + " opportunities mapped" :
      points.length + " of " + records.length + " have coordinates; " + (renderedCount || 0) + " plotted") + " · " +
      exactCount + " address/facility-level · " + siteCount + " site vicinity · " + approximateCount + " municipal approximations" +
      (records.length - points.length ? " · " + (records.length - points.length) + " without usable coordinates" : "");
    byId("map-count").textContent = String(renderedCount || 0);
  }

  // DOM markers do not depend on the basemap's style, glyphs or WebGL data layers.
  // Group nearby screen positions; shared coordinates remain selectable at any zoom.
  var markerOptions = { id: "opportunity-clusters", clusterRadius: 54 };
  var activeMarkers = [];
  var didFit = false;
  function fitOpportunities(duration) {
    if (!state.map) return;
    var coords = mapGeoJson(state.mapRecords).features.map(function (f) { return f.geometry.coordinates; });
    if (!coords.length) return;
    var bounds = coords.reduce(function (b, p) { return b.extend(p); }, new maplibregl.LngLatBounds(coords[0], coords[0]));
    var canvas = state.map.getCanvas();
    if (!canvas.clientWidth || !canvas.clientHeight) return false;
    var padding = Math.max(16, Math.min(48, Math.floor(Math.min(canvas.clientWidth, canvas.clientHeight) / 6)));
    state.map.fitBounds(bounds, { padding: padding, maxZoom: 10, duration: duration });
    return true;
  }
  function renderOpportunityMarkers() {
    activeMarkers.forEach(function (marker) { marker.remove(); });
    activeMarkers = [];
    if (!state.map) { renderMapFallback(state.mapRecords); return; }
    var features = mapGeoJson(state.mapRecords).features;
    var groups = [];
    var plotted = 0;
    try {
      features.forEach(function (f) {
        var point = state.map.project(f.geometry.coordinates);
        var group = groups.find(function (g) { return Math.hypot(g.point.x - point.x, g.point.y - point.y) < markerOptions.clusterRadius; });
        if (!group) {
          group = { point: point, coordinates: f.geometry.coordinates, features: [] };
          groups.push(group);
        }
        group.features.push(f);
      });
      groups.forEach(function (group) {
        var n = group.features.length;
        var first = group.features[0];
        var button = textEl("button", n > 1 ? markerOptions.id : "opportunity-point", n > 1 ? n : "");
        button.type = "button";
        button.setAttribute("aria-label", n > 1 ? n + " opportunities; tap to view" : first.properties.title);
        var mobile = window.matchMedia("(max-width: 760px)").matches;
        var size = n > 1 ? (mobile ? 44 : 38) : (mobile ? 36 : 26);
        Object.assign(button.style, {
          width: size + "px", height: size + "px", borderRadius: "50%", padding: "0",
          border: first.properties.precision === "municipality" && n === 1 ? "3px dashed white" : "3px solid white",
          opacity: n === 1 && first.properties.precision !== "address" ? "0.82" : "1",
          background: n > 1 ? "#174a3b" : first.properties.lane === "industrial_equipment" ? "#1687bd" : "#27945f",
          color: "#fff", font: "bold 13px system-ui", boxShadow: "0 1px 6px #173b2b99",
          cursor: "pointer", display: "grid", placeItems: "center", zIndex: "2", touchAction: "manipulation"
        });
        button.addEventListener("click", function (event) {
          event.stopPropagation();
          var popup = new maplibregl.Popup({ closeButton: true, closeOnClick: true, maxWidth: "min(310px, 80vw)", offset: 18 });
          var items = group.features.map(function (f) { return state.records.find(function (r) { return String(r.id) === f.properties.id; }); }).filter(Boolean);
          if (items.length === 1) popup.setDOMContent(mapPopup(items[0]));
          else {
            var list = textEl("div", "op-map-popup", "");
            list.style.maxHeight = "260px";
            list.style.overflowY = "auto";
            list.appendChild(textEl("strong", "", items.length + " opportunities in this area"));
            items.forEach(function (rec) {
              var choice = textEl("button", "", rec.title);
              choice.type = "button";
              choice.style.width = "100%";
              choice.style.whiteSpace = "normal";
              choice.style.textAlign = "left";
              choice.addEventListener("click", function () { popup.remove(); focusMapRecord(rec); });
              list.appendChild(choice);
            });
            popup.setDOMContent(list);
          }
          popup.setLngLat(group.coordinates).addTo(state.map);
        });
        activeMarkers.push(new maplibregl.Marker({ element: button, anchor: "center" }).setLngLat(group.coordinates).addTo(state.map));
        plotted += n;
      });
    } catch (error) {
      console.error("Comintel opportunity markers:", error);
    }
    updateMapStatus(state.mapRecords, plotted);
  }

  function renderMap(records) {
    state.mapRecords = records.slice();
    renderOpportunityMarkers();
    if (state.map && state.mapLoaded && !didFit && mapGeoJson(records).features.length) {
      didFit = !!fitOpportunities(0);
      renderOpportunityMarkers();
    }
  }

  // Keep geographically qualified records usable even when external map services fail.
  var mapRetryStarted = false;
  function renderMapFallback(records) {
    var node = byId("opportunity-map");
    if (!node || state.map) return;
    var points = mapGeoJson(records).features;
    node.classList.add("op-map-fallback");
    node.replaceChildren();
    node.appendChild(textEl("h4", "", "Interactive map unavailable"));
    node.appendChild(textEl("p", "", "Open an individual location on OpenStreetMap. Approximate coordinates are not exact project addresses."));
    var list = textEl("ul", "op-map-location-list", "");
    points.forEach(function (f) {
      var rec = records.find(function (r) { return String(r.id) === f.properties.id; });
      if (!rec) return;
      var coords = f.geometry.coordinates;
      var li = textEl("li", "", "");
      var a = textEl("a", "", rec.title + " — " + rec.city);
      a.href = "https://www.openstreetmap.org/?mlat=" + coords[1] + "&mlon=" + coords[0] + "#map=" + (f.properties.precision === "address" ? 15 : 10) + "/" + coords[1] + "/" + coords[0];
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.dataset.recordId = String(rec.id);
      li.appendChild(a);
      li.appendChild(textEl("span", "", " (" + f.properties.precision.replace("_", " ") + ")"));
      list.appendChild(li);
    });
    if (points.length) node.appendChild(list);
    else node.appendChild(textEl("p", "", "No verified map coordinates for the current selection."));
    updateMapStatus(records, 0);
    byId("map-count").textContent = "0";
    byId("map-status").textContent = "Interactive map unavailable · " + points.length + " of " + records.length + " records have usable coordinates.";
    ["map-fit", "map-fullscreen"].forEach(function (id) { var b = byId(id); if (b) b.disabled = true; });
  }
  function initializeMap() {
    var mapNode = byId("opportunity-map");
    if (!mapNode || state.map) return;
    if (!window.maplibregl) {
      renderMapFallback(state.mapRecords);
      if (!mapRetryStarted) {
        mapRetryStarted = true;
        var css = document.createElement("link");
        css.rel = "stylesheet"; css.href = "https://cdn.jsdelivr.net/npm/maplibre-gl@5.6.2/dist/maplibre-gl.css";
        document.head.appendChild(css);
        var script = document.createElement("script");
        script.src = "https://cdn.jsdelivr.net/npm/maplibre-gl@5.6.2/dist/maplibre-gl.js";
        script.onload = initializeMap;
        document.head.appendChild(script);
      }
      return;
    }
    mapNode.classList.remove("op-map-fallback");
    mapNode.replaceChildren();
    try {
      state.map = new maplibregl.Map({
        container: mapNode,
        style: "https://tiles.openfreemap.org/styles/positron",
        center: [-79.45, 44.05],
        zoom: 5.4,
        minZoom: 4,
        maxZoom: 18,
        maxBounds: [[-96.5, 40.5], [-73.2, 57.5]],
        attributionControl: true,
        cooperativeGestures: true
      });
    } catch (error) {
      console.error("Comintel map initialization:", error);
      state.map = null;
      renderMapFallback(state.mapRecords);
      return;
    }
    state.map.addControl(new maplibregl.NavigationControl({ visualizePitch: false, showCompass: false }), "top-right");
    state.map.addControl(new maplibregl.ScaleControl({ maxWidth: 110, unit: "metric" }), "bottom-left");
    var mapInstance = state.map;
    window.setTimeout(function () {
      if (state.map !== mapInstance || state.mapLoaded) return;
      state.map = null;
      mapInstance.remove();
      activeMarkers = [];
      renderMapFallback(state.mapRecords);
    }, 15000);
    state.map.on("load", function () {
      state.mapLoaded = true;
      ["map-fit", "map-fullscreen"].forEach(function (id) { var b = byId(id); if (b) b.disabled = false; });
      state.map.resize();
      if (!didFit && mapGeoJson(state.mapRecords).features.length) didFit = !!fitOpportunities(0);
      renderOpportunityMarkers();
    });
    state.map.on("moveend", renderOpportunityMarkers);
    state.map.on("resize", renderOpportunityMarkers);
    var fit = byId("map-fit");
    if (fit) fit.addEventListener("click", function () { if (state.mapLoaded) fitOpportunities(350); });
    var full = byId("map-fullscreen");
    if (full) full.addEventListener("click", function () {
      if (!state.map || !state.mapLoaded) return;
      var panel = byId("op-map-panel");
      function toggleExpanded() {
        var expanded = panel.classList.toggle("op-map-expanded");
        full.textContent = expanded ? "Exit full screen" : "Full screen";
        full.setAttribute("aria-pressed", String(expanded));
        window.requestAnimationFrame(function () { state.map.resize(); });
      }
      if (panel.classList.contains("op-map-expanded")) { toggleExpanded(); return; }
      if (!document.fullscreenElement && panel.requestFullscreen) {
        panel.requestFullscreen().catch(toggleExpanded);
      } else if (document.fullscreenElement && document.exitFullscreen) document.exitFullscreen();
      else toggleExpanded();
    });
    if (window.ResizeObserver) {
      var observer = new ResizeObserver(function () { if (state.map) state.map.resize(); });
      observer.observe(mapNode);
    }
    document.addEventListener("keydown", function (event) {
      var panel = byId("op-map-panel");
      if (event.key === "Escape" && panel && panel.classList.contains("op-map-expanded") && full) full.click();
    });
    document.addEventListener("fullscreenchange", function () {
      if (full) full.textContent = document.fullscreenElement ? "Exit full screen" : "Full screen";
      window.setTimeout(function () { if (state.map) state.map.resize(); }, 100);
    });
  }
  function initialize(records, published, today) {
    state.records = records;
    showWindow(today, records);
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
      var items = selectLiveRecords(list, today, payload.minimum_records === 50 ? 50 : 0);
      fetch("./data/opportunity-map-overrides.json", { cache: "no-store" })
        .then(function (response) { if (!response.ok) throw Error("Map override file unavailable"); return response.json(); })
        .catch(function () { return { records: {} }; })
        .then(function (mapData) {
          var overrides = mapData && mapData.records && typeof mapData.records === "object" ? mapData.records : {};
          items.forEach(function (item) {
            var override = overrides[String(item.id || "")];
            if (!override || override.expected_address !== item.address || override.expected_city !== item.city ||
                !validUrl(override.map_source_url) || typeof override.map_note !== "string" || !override.map_note.trim()) return;
            if (override.map_precision === "unmapped") {
              delete item.map_latitude;
              delete item.map_longitude;
              item.map_precision = "unmapped";
            } else if (["address", "site_vicinity", "municipality"].includes(override.map_precision) &&
                typeof override.map_latitude === "number" && typeof override.map_longitude === "number" &&
                Number.isFinite(override.map_latitude) && Number.isFinite(override.map_longitude) &&
                override.map_latitude >= 41 && override.map_latitude <= 57 &&
                override.map_longitude >= -96 && override.map_longitude <= -74) {
              item.map_latitude = override.map_latitude;
              item.map_longitude = override.map_longitude;
              item.map_precision = override.map_precision;
            } else return;
            item.map_note = override.map_note;
            item.map_source_url = override.map_source_url;
            item.map_source_name = override.map_source_name;
          });
          initialize(items, payload.published_on || "", today);
          // Optional photo assets never block displaying procurement research.
          fetch("/project-photo-map.json", {cache:"no-cache"})
            .then(function (response) { if (!response.ok) throw Error("Photo map unavailable"); return response.json(); })
            .then(function (photos) {
              if (!photos || typeof photos !== "object" || Array.isArray(photos)) return;
              state.photos = photos;
              render();
            }).catch(function () {});
        });
    })
    .catch(function () {
      // Preserve approved build-time cards when the optional interactive feed fails.
      if (document.querySelector("[data-initial-research]")) {
        byId("op-results").setAttribute("aria-busy", "false");
        byId("op-result-count").textContent = "Dated published snapshot shown; interactive filters unavailable";
        byId("publication-status").textContent = "Live feed unavailable. Verify the dated snapshot with the issuer.";
        return;
      }
      initialize([], "", today);
      byId("publication-status").textContent = "No public briefing available";
    });
})();
