/* Optional analytics: no Google request until explicit consent. */
(function () {
  "use strict";
  var id = "G-CN6VHERC0Y", key = "comintel-analytics-consent", active = false;
  function read() { try { return localStorage.getItem(key); } catch (_) { return null; } }
  function save(value) { try { localStorage.setItem(key, value); } catch (_) {} }
  function start() {
    if (active) return;
    active = true;
    window["ga-disable-" + id] = false;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag("js", new Date());
    window.gtag("config", id, {send_page_view:false, allow_google_signals:false, allow_ad_personalization_signals:false});
    window.gtag("event", "page_view", {page_location:location.origin + location.pathname, page_referrer:document.referrer.split(/[?#]/)[0]});
    var s = document.createElement("script"); s.async = true;
    s.src = "https://www.googletagmanager.com/gtag/js?id=" + id;
    document.head.appendChild(s);
  }
  function event(name) { if (active && !window["ga-disable-" + id]) window.gtag("event", name); }
  function init() {
    var footer = document.querySelector("footer") || document.body;
    var panel = document.createElement("div");
    panel.style.cssText = "padding:12px;max-width:72rem;margin:auto;font:inherit;color:inherit";
    var notice = document.createElement("p");
    notice.textContent = "Optional Google Analytics helps us understand visits and usage. Google receives analytics data, including device and traffic information. You can decline or change your choice anytime.";
    var accept = document.createElement("button"), decline = document.createElement("button"), settings = document.createElement("button");
    [accept,decline,settings].forEach(function(b){b.type="button";b.style.cssText="padding:8px;margin:4px;cursor:pointer;color:#172b3d;background:#fff;border:1px solid #8294a3;border-radius:4px";});
    accept.textContent="Allow analytics"; decline.textContent="Decline analytics"; settings.textContent="Analytics preferences";
    var link=document.createElement("a"); link.href="https://policies.google.com/privacy"; link.textContent="Google privacy policy"; notice.append(" ",link);
    panel.append(notice,accept,decline,settings); footer.appendChild(panel);
    function show(open){notice.hidden=accept.hidden=decline.hidden=!open;}
    accept.onclick=function(){save("yes");start();show(false);};
    decline.onclick=function(){save("no");window["ga-disable-"+id]=true;show(false);if(active)location.reload();};
    settings.onclick=function(){show(notice.hidden);};
    if(read()==="yes")start();
    show(read()===null);
    document.addEventListener("click",function(e){
      var el=e.target.closest && e.target.closest("a,button");
      if(!el)return;
      if(el.closest(".op-map-popup") || el.closest(".maplibregl-marker"))event("map_interaction");
      else if(el.closest(".op-card[data-record-id]"))event("opportunity_click");
      else if(el.matches('a[href^="mailto:"]'))event("contact_click");
    });
    // The form dispatches this only after validation and draft preparation.
    document.addEventListener("comintel:sample-request-intent",function(){event("sample_request_intent");});
  }
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
}());
