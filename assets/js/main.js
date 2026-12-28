/* Yinuo Archery — shared behaviors (vanilla JS, no dependencies) */
(function () {
  "use strict";

  /* ---------- Mobile hamburger menu ---------- */
  var toggle = document.getElementById("navToggle");
  var nav = document.getElementById("mainNav");

  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
    nav.addEventListener("click", function (e) {
      if (e.target.tagName === "A") {
        nav.classList.remove("open");
        toggle.setAttribute("aria-expanded", "false");
      }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && nav.classList.contains("open")) {
        nav.classList.remove("open");
        toggle.setAttribute("aria-expanded", "false");
        toggle.focus();
      }
    });
  }

  /* ---------- Product category filter (products.html) ---------- */
  var filterBar = document.getElementById("filterBar");
  var grid = document.getElementById("productGrid");
  var noResults = document.getElementById("noResults");

  if (filterBar && grid) {
    var cards = Array.prototype.slice.call(grid.querySelectorAll(".product-card"));
    var buttons = Array.prototype.slice.call(filterBar.querySelectorAll(".filter-btn"));

    buttons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var cat = btn.getAttribute("data-cat");
        buttons.forEach(function (b) { b.classList.remove("active"); });
        btn.classList.add("active");
        var visible = 0;
        cards.forEach(function (card) {
          var match = cat === "all" || card.getAttribute("data-cat") === cat;
          card.style.display = match ? "" : "none";
          if (match) visible++;
        });
        if (noResults) noResults.hidden = visible !== 0;
      });
    });
  }

  /* ---------- zh tile → products.html?cat= zh ---------- */
  Array.prototype.slice.call(document.querySelectorAll(".cat-tile[data-cat-filter]"))
    .forEach(function (tile) {
      tile.href = "products.html?cat=" + encodeURIComponent(tile.getAttribute("data-cat-filter"));
    });

  /* ---------- Lightbox (zh) ---------- */
  var lb = document.getElementById("lightbox");
  if (lb) {
    var lbImg = lb.querySelector("img");
    function openLb(src) {
      if (!src) return;
      lbImg.src = src;
      lb.classList.add("open");
      document.body.style.overflow = "hidden";
    }
    function closeLb() {
      lb.classList.remove("open");
      document.body.style.overflow = "";
    }
    lb.addEventListener("click", closeLb);
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") closeLb();
    });
    // 商品图/详情主图: 不再点击放大 (移除放大功能, 避免误触)
    // 点细节缩略图 → 切换主图显示对应细节 (不放大, 不弹层)
    var detailThumb = document.querySelector(".detail-thumb img");
    var mainSrc = detailThumb ? detailThumb.src : "";
    document.querySelectorAll(".media-thumbs img").forEach(function (chip) {
      chip.addEventListener("click", function () {
        document.querySelectorAll(".media-thumbs img").forEach(function (c) {
          c.classList.remove("active");
        });
        chip.classList.add("active");
        // 切换主图: 点第 1 张细节图 → 主图显示该细节; 再点一次 → 恢复完整弓
        if (detailThumb) {
          if (detailThumb.dataset.orig === "1") {
            // 已切换 → 恢复完整弓
            detailThumb.src = mainSrc;
            detailThumb.dataset.orig = "";
          } else {
            // 切换 → 显示细节
            detailThumb.src = chip.src;
            detailThumb.dataset.orig = "1";
          }
        }
      });
    });
  }

  /* ---------- zh (IntersectionObserver) ---------- */
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) {
          en.target.classList.add("visible");
          io.unobserve(en.target);
        }
      });
    }, { threshold: 0.12 });
    document.querySelectorAll(".reveal").forEach(function (el) { io.observe(el); });
  } else {
    document.querySelectorAll(".reveal").forEach(function (el) { el.classList.add("visible"); });
  }

  /* ---------- Inquiry form (contact.html) ---------- */
  var form = document.getElementById("inquiryForm");
  if (form) {
    var errorBox = document.getElementById("formError");
    var statusBox = document.getElementById("formStatus");
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var name = form.name.value.trim();
      var company = form.company.value.trim();
      var email = form.email.value.trim();
      var country = form.country.value.trim();
      var message = form.message.value.trim();
      var emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
      var valid = name && company && country && message && emailOk;
      if (!valid) {
        if (errorBox) errorBox.hidden = false;
        if (statusBox) { statusBox.hidden = true; statusBox.textContent = ""; }
        return;
      }
      if (errorBox) errorBox.hidden = true;
      var w3 = form.getAttribute("data-w3");
      var payload = {
        name: name, company: company, email: email,
        country: country, message: message, subject: "Inquiry from " + company
      };
      // UTM / referral 来源捕获 (投流归因): 提交时带进 leads.jsonl
      try {
        var qs = new URLSearchParams(location.search);
        ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"].forEach(function (k) {
          var v = qs.get(k);
          if (v) payload[k] = v;
        });
        if (!payload.source && document.referrer) payload.referrer = document.referrer;
      } catch (eUtm) {}
      if (w3) {
        // (zh) Web3Forms: zh, zh
        if (statusBox) { statusBox.hidden = false; statusBox.textContent = "Sending…"; }
        fetch("https://api.web3forms.com/submit", {
          method: "POST",
          headers: { "Content-Type": "application/json", "Accept": "application/json" },
          body: JSON.stringify({ access_key: w3, subject: payload.subject, message:
            "Company: " + company + "\nCountry: " + country + "\n\n" + message +
            "\n\nReply to: " + email, from_name: name + " (" + company + ")" })
        }).then(function (r) { return r.json(); })
          .then(function (d) {
            if (statusBox) {
              statusBox.hidden = false;
              statusBox.textContent = d.success
                ? "Thanks, " + name + "! Your inquiry has been received — we reply within one business day."
                : "Something went wrong sending. Please email us directly or use WhatsApp.";
            }
            if (d.success) form.reset();
            try { if (window.yna && window.yna.track) window.yna.track("generate_lead", { form: "inquiry", channel: "web3forms" }); } catch (er) {}
          })
          .catch(function () {
            if (statusBox) {
              statusBox.hidden = false;
              statusBox.textContent = "Network error. Please email us directly or use WhatsApp.";
            }
          });
      } else {
        // Post to the site's own lead API so inquiries land in /admin + leads.jsonl
        if (statusBox) { statusBox.hidden = false; statusBox.textContent = "Sending…"; }
        fetch("/lead", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        }).then(function (r) { return r.json(); })
          .then(function (d) {
            if (statusBox) {
              statusBox.hidden = false;
              statusBox.textContent = (d && d.ok)
                ? "Thanks, " + name + "! Your inquiry has been received — we reply within one business day."
                : "Something went wrong sending. Please email us directly or use WhatsApp.";
            }
            if (d && d.ok) form.reset();
            try { if (d && d.ok && window.yna && window.yna.track) window.yna.track("generate_lead", { form: "inquiry", channel: "site-lead-api" }); } catch (er) {}
          })
          .catch(function () {
            if (statusBox) {
              statusBox.hidden = false;
              statusBox.textContent = "Network error. Please email us directly or use WhatsApp.";
            }
          });
      }
    });
  }

  /* ---------- zh URL ?cat= zh ---------- */
  if (filterBar && grid) {
    var q = new URLSearchParams(location.search).get("cat");
    if (q) {
      var target = Array.prototype.slice.call(
        filterBar.querySelectorAll(".filter-btn")
      ).find(function (b) { return b.getAttribute("data-cat") === q; });
      if (target) target.click();
    }
  }

  /* ---------- EDM subscribe (footer) ---------- */
  var edm = document.getElementById("edmForm");
  if (edm) {
    edm.addEventListener("submit", function (e) {
      e.preventDefault();
      var email = (edm.querySelector("input[type=email]") || {}).value || "";
      var note = (edm.querySelector("input[type=text][name=note], input[name=name]") || {}).value || "";
      var msg = edm.parentElement.querySelector(".edm-msg");
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) {
        if (msg) { msg.textContent = "Please enter a valid email."; msg.className = "edm-msg err"; }
        return;
      }
      fetch("/subscribe", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email: email, note: note, page: location.pathname, ts: new Date().toISOString() }) })
        .then(function (r) { return r.json(); })
        .then(function () {
          if (msg) { msg.textContent = "Subscribed — we'll send new products and OEM programs. Thank you!"; msg.className = "edm-msg ok"; }
          edm.reset();
          try { if (window.yna && window.yna.track) window.yna.track("subscribe", { page: location.pathname }); } catch (er) {}
        })
        .catch(function () {
          if (msg) { msg.textContent = "Something went wrong. Please email jinjintao148@gmail.com instead."; msg.className = "edm-msg err"; }
        });
    });
  }

  /* ---------- Language switcher (EN <-> RU) ---------- */
  (function () {
    var sw = document.getElementById("langSwitch");
    if (!sw) return;
    sw.addEventListener("click", function (e) {
      var btn = e.target.closest(".lang-btn");
      if (!btn || btn.classList.contains("active")) return;
      var target = btn.getAttribute("data-target-lang");
      var path = window.location.pathname;
      var next;
      if (target === "ru") {
        // 已经在俄语 → 不动
        if (path === "/ru" || path.indexOf("/ru/") === 0 || path === "/ru" + path) return;
        // 首页特殊处理: / → /ru/
        if (path === "/" || path === "") {
          next = "/ru/";
        } else {
          next = "/ru" + path;
        }
      } else {
        // 目标语言是英语: 去掉 /ru 前缀
        // 修复: 用 startsWith("/ru") 而不是 indexOf("/ru/") === 0
        // 因为 /ru/products.html 的 indexOf("/ru/") 返回 -1 (不是0), 导致 replace 不执行
        if (path === "/ru" || path === "/ru/") {
          next = "/";
        } else if (path.indexOf("/ru/") === 0) {
          next = path.substring(3); // 去掉 "ru" 前缀, 保留开头的 "/" → /products.html
        } else if (path.indexOf("/ru") === 0 && path.length > 3) {
          // /ru/xxx.html 形式 (如 /ru/products.html)
          // 检查 /ru 后面紧跟的是 / 还是字母(即 /ru/products.html 这种情况不存在, 因为目录是 /ru/products/)
          // 实际上 /ru/products.html 中 /ru 后面是 /, 所以 indexOf("/ru/") 应该 === 0
          // 但为了安全, 也处理 /ru 直接跟字母的情况
          var afterRu = path.substring(3);
          if (afterRu.charAt(0) === "/") {
            next = afterRu;
          } else {
            // /ru 后面直接跟字母, 不是有效的俄语路径, 保持原样
            next = path;
          }
        } else {
          next = path;
        }
      }
      window.location.href = next;
    });
  })();

  /* ---------- Scroll position memory ----------
     记住用户离开页面时的滚动位置, 点浏览器"返回"时自动跳回原位置,
     不用从顶部重新滚下来。 */
  (function () {
    try {
      var key = "scroll:" + window.location.pathname + window.location.search;
      // 页面卸载前保存
      window.addEventListener("beforeunload", function () {
        sessionStorage.setItem(key, String(window.scrollY));
      });
      // 前进/后退时恢复 (bfcache 激活时)
      window.addEventListener("pageshow", function (e) {
        if (e.persisted) {
          var y = parseInt(sessionStorage.getItem(key) || "0", 10);
          if (y > 0) window.scrollTo(0, y);
        }
      });
      // 兜底: 普通刷新/返回时也恢复
      window.addEventListener("load", function () {
        var y = parseInt(sessionStorage.getItem(key) || "0", 10);
        if (y > 0 && !window.performance || (window.performance && !performance.getEntriesByType("navigation")[0].type)) {
          // 仅在非首次加载时恢复
          setTimeout(function () { window.scrollTo(0, y); }, 50);
          sessionStorage.removeItem(key);
        }
      });
    } catch (e) { /* sessionStorage 不可用时静默失败 */ }
  })();

  /* ---------- Big "Back" button on sub-pages ----------
     所有非首页页面顶部显示大号返回按钮, 比面包屑更显眼, 点击回上一页。 */
  (function () {
    var path = window.location.pathname;
    // 只在产品详情页显示 (列表页顶部已有导航条, 不需要重复)
    // 注意: 英文版路径 /products/xxx.html, 俄语版 /ru/products/xxx.html, 都要匹配
    if (path === "/" || path === "/index.html" || path === "/ru/" || path === "/ru/index.html") return;
    if (path.indexOf("/products/") < 0) return;

    var isRu = path.indexOf("/ru") === 0;
    var backLabel = isRu ? "Назад" : "Back";
    var base = isRu ? "/ru" : "";

    // 确定返回目标: 优先 history 上一页, 否则按页面类型回列表/首页
    function backTarget() {
      if (window.history.length > 1) return window.history.back;
      // 产品详情页 → 产品列表
      if (path.indexOf("/products/") === base.length && path.indexOf(base + "/products/") === 0) {
        return base + "/products.html";
      }
      return base + "/";
    }

    var bar = document.createElement("div");
    bar.className = "back-bar";
    var btn = document.createElement("button");
    btn.className = "back-btn";
    btn.innerHTML =
      '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5"></path><path d="M12 19l-7-7 7-7"></path></svg>' +
      '<span>' + backLabel + '</span>';
    btn.addEventListener("click", function () {
      if (window.history.length > 1) {
        window.history.back();
      } else {
        window.location.href = backTarget() === window.history.back ? base + "/" : (typeof backTarget() === "string" ? backTarget() : base + "/");
      }
    });
    bar.appendChild(btn);

    var main = document.querySelector("main");
    if (main) main.parentNode.insertBefore(bar, main);
  })();

  /* ---------- 滚动显现 + 数字滚动 + 产品卡 tilt ---------- */
  function initMotion() {
    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    // 给关键区块加 reveal（section 内的标题/网格/卡片）
    var targets = document.querySelectorAll(".section-title, .grid-2, .grid-3, .grid-4, .stats-strip, .card, .product-card, .cat-card, .hero-figure, .detail-info, .media-gallery");
    targets.forEach(function (el) { el.classList.add("reveal"); });
    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          if (e.isIntersecting) {
            e.target.classList.add("in-view");
            // 统计数字滚动
            if (e.target.classList.contains("stats-strip")) countUp(e.target);
            io.unobserve(e.target);
          }
        });
      }, { threshold: 0.15, rootMargin: "0px 0px -40px 0px" });
      targets.forEach(function (el) { io.observe(el); });
    } else {
      // 不支持则直接显示
      targets.forEach(function (el) { el.classList.add("in-view"); });
    }
    // 产品卡轻微 3D tilt
    document.querySelectorAll(".card, .product-card").forEach(function (card) {
      card.addEventListener("mousemove", function (ev) {
        var r = card.getBoundingClientRect();
        var px = (ev.clientX - r.left) / r.width - 0.5;
        var py = (ev.clientY - r.top) / r.height - 0.5;
        card.style.transform = "translateY(-8px) rotateX(" + (-py * 4) + "deg) rotateY(" + (px * 5) + "deg)";
      });
      card.addEventListener("mouseleave", function () { card.style.transform = ""; });
    });
  }
  function countUp(strip) {
    strip.querySelectorAll(".stat b").forEach(function (el) {
      var raw = el.textContent.trim();
      var m = raw.match(/^([\d,]+)(.*)$/);
      if (!m) return; // 非纯数字（如 48h）跳过
      var target = parseInt(m[1].replace(/,/g, ""), 10);
      var suffix = m[2];
      var dur = 1200, t0 = null;
      function step(ts) {
        if (!t0) t0 = ts;
        var p = Math.min((ts - t0) / dur, 1);
        var eased = 1 - Math.pow(1 - p, 3);
        el.textContent = Math.round(target * eased).toLocaleString() + suffix;
        if (p < 1) requestAnimationFrame(step);
      }
      requestAnimationFrame(step);
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initMotion);
  else initMotion();
})();

/* ===== YouTube 嵌入初始化：data-yt-id 有值则加载 iframe，无值保留占位 ===== */
(function () {
  function initYtEmbeds() {
    document.querySelectorAll(".yt-embed").forEach(function (el) {
      var id = (el.getAttribute("data-yt-id") || "").trim();
      var title = el.getAttribute("data-yt-title") || "Video";
      if (!id) return; /* 占位状态，不动 */
      el.setAttribute("data-yt-id", ""); /* 防重 */
      el.innerHTML = "";
      var f = document.createElement("iframe");
      f.src = "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(id) + "?rel=0&modestbranding=1";
      f.title = title;
      f.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";
      f.allowFullscreen = true;
      f.loading = "lazy";
      el.appendChild(f);
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initYtEmbeds);
  else initYtEmbeds();
})();
