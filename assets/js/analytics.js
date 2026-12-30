/* Yinuo Archery — site instrumentation & social layer (P0)
 * Loads GA4 + GTM from assets/config.json, fires unified events,
 * injects OpenGraph/Twitter cards, and tags the page for 404.
 * Kept dependency-free so it works on the static build and survives
 * a move to any host. IDs are read from config.json (empty = no-op,
 * safe to ship before GA4/GTM are provisioned).
 */
(function () {
  "use strict";

  var ASSET = /\/products\/[^/]*\.html$/.test(location.pathname) ? "../assets/" : "assets/";
  var SITE = "https://yinuo-archery-production.up.railway.app";
  var DEFAULT_IMG = SITE + "/assets/images/archery/hero_factory.jpg?v=1797077522";

  function loadConfig(cb) {
    try {
      fetch(ASSET + "config.json", { cache: "no-cache" })
        .then(function (r) { return r.ok ? r.json() : {}; })
        .then(function (cfg) { cb(cfg || {}); })
        .catch(function () { cb({}); });
    } catch (e) { cb({}); }
  }

  /* ---------- analytics bootstrap ---------- */
  function setupAnalytics(cfg) {
    SITE = cfg.siteUrl || SITE;
    window._ga4 = cfg.ga4Id || "";
    window._gtm = cfg.gtmId || "";
    // Global event surface — call window.yna.track(name, params) anywhere.
    window.yna = window.yna || {};
    window.yna.track = track;
    window.yna.get = function (k) { return cfg[k]; };

    if (window._ga4) injectGtag(window._ga4);
    if (window._gtm) injectGtm(window._gtm);

    // page_view (GA4) + a lightweight internal counter for GTM-only setups
    track("page_view", { page_title: document.title, page_location: location.href });
    _api_beacon();
    bindAutoEvents();
  }

  function injectGtag(id) {
    var s = document.createElement("script");
    s.async = true;
    s.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(id);
    document.head.appendChild(s);
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag("js", new Date());
    window.gtag("config", id, { send_page_view: true });
  }

  function injectGtm(id) {
    var s = document.createElement("script");
    s.async = true;
    s.src = "https://www.googletagmanager.com/gtm.js?id=" + encodeURIComponent(id);
    document.head.appendChild(s);
  }

  /* ---------- 访问统计 beacon: 每会话首次访问该页, 上报后台 /api/beacon ---------- */
  function _api_beacon() {
    try {
      var key = "yn_beacon_" + location.pathname;
      if (sessionStorage.getItem(key)) return;
      sessionStorage.setItem(key, "1");
      var url = ASSET.replace(/\/$/, "") + "/../api/beacon";
      if (/\/products\//.test(location.pathname)) url = "../api/beacon"; else url = "api/beacon";
      var payload = JSON.stringify({
        page: location.pathname,
        ref: (document.referrer || "").slice(0, 120),
        ua: (navigator.userAgent || "").slice(0, 80)
      });
      var blob = new Blob([payload], { type: "application/json" });
      if (navigator.sendBeacon) navigator.sendBeacon(url, blob);
      else fetch(url, { method: "POST", body: payload, headers: { "Content-Type": "application/json" }, keepalive: true });
    } catch (e) {}
  }

  /* ---------- event API ---------- */
  function track(name, params) {
    params = params || {};
    try {
      if (window.gtag) window.gtag("event", name, params);
      if (window.dataLayer) window.dataLayer.push({ event: name, yn_event: name, params: params });
    } catch (e) { /* never let analytics break the page */ }
  }

  function bindAutoEvents() {
    // product tile / card clicks (delegated)
    document.addEventListener("click", function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest("a[data-cat-filter], a.cat-tile, a.product-card, a[data-track]") : null;
      if (!a) {
        // any link to a product page
        var pl = ev.target && ev.target.closest ? ev.target.closest('a[href*="products/"]') : null;
        if (pl && /products\/[^/]+\.html$/.test(pl.getAttribute("href") || "")) {
          track("view_product", { product: pl.getAttribute("href"), page: location.pathname });
        }
        return;
      }
      track("view_product_list", { filter: a.getAttribute("data-cat-filter") || a.textContent.trim().slice(0, 40), page: location.pathname });
    }, true);
  }

  /* ---------- OpenGraph / Twitter cards ---------- */
  function injectSocial(cfg) {
    var head = document.head;
    var title = document.title;
    var desc = (head.querySelector('meta[name="description"]') || {}).content || "";
    var ogTitle = title;
    var ogDesc = desc;
    var ogImg = DEFAULT_IMG;

    // product detail pages: prefer first product image + name
    var isProduct = /products\/[^/]+\.html$/.test(location.pathname);
    if (isProduct) {
      var h1 = document.querySelector("h1");
      if (h1) ogTitle = h1.textContent.trim() + " — Yinuo Archery";
      var img = document.querySelector("figure img, .product-hero img, .gallery img, .product-gallery img");
      if (img && img.getAttribute("src")) ogImg = absolutize(img.getAttribute("src"));
    }
    var url = location.origin === "http://127.0.0.1" || location.origin === "http://localhost" ? (SITE + (location.pathname === "/" ? "/" : location.pathname)) : location.href;

    setMeta("og:type", isProduct ? "product" : "website");
    setMeta("og:site_name", "Yinuo Archery");
    setMeta("og:title", ogTitle);
    setMeta("og:description", ogDesc);
    setMeta("og:url", url);
    setMeta("og:image", ogImg);
    setMeta("og:locale", "en_US");
    setMeta("og:locale:alternate", "zh_CN");
    setMeta("twitter:card", "summary_large_image");
    setMeta("twitter:title", ogTitle);
    setMeta("twitter:description", ogDesc);
    setMeta("twitter:image", ogImg);
  }

  function setMeta(prop, content) {
    if (!content) return;
    var m = document.head.querySelector('meta[property="' + prop + '"]') ||
            document.head.querySelector('meta[name="' + prop + '"]');
    if (!m) {
      m = document.createElement("meta");
      if (prop.indexOf("og:") === 0 || prop.indexOf("twitter:") === 0) m.setAttribute("property", prop);
      else m.setAttribute("name", prop);
      document.head.appendChild(m);
    }
    m.setAttribute("content", content);
  }

  function absolutize(src) {
    if (/^https?:\/\//.test(src)) return src;
    if (src.indexOf("../assets") === 0 || src.indexOf("assets") === 0) {
      return SITE + (location.pathname.replace(/products\/[^/]+\.html$/, "") ) + src.replace(/^\.\.\//, "");
    }
    return SITE + "/" + src;
  }

  /* ---------- boot ---------- */
  loadConfig(function (cfg) {
    setupAnalytics(cfg);
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", function () { injectSocial(cfg); });
    } else {
      injectSocial(cfg);
    }
  });
})();
