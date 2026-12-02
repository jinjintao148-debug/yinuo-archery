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
    // (zh) zh & zh
    document.querySelectorAll(".product-thumb img, .detail-thumb img").forEach(function (img) {
      img.style.cursor = "zoom-in";
      img.addEventListener("click", function () { openLb(img.currentSrc || img.src); });
    });
    // (zh) zh: zh + zh
    document.querySelectorAll(".media-thumbs img").forEach(function (chip) {
      chip.addEventListener("click", function () {
        document.querySelectorAll(".media-thumbs img").forEach(function (c) {
          c.classList.remove("active");
        });
        chip.classList.add("active");
        var main = document.querySelector(".detail-thumb img");
        if (main) main.src = chip.src;
        openLb(chip.src);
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
          })
          .catch(function () {
            if (statusBox) {
              statusBox.hidden = false;
              statusBox.textContent = "Network error. Please email us directly or use WhatsApp.";
            }
          });
      } else {
        // (zh) zh: zh (zh)
        var mailto = "mailto:inquiry@yinuoarchery.com?subject=" +
          encodeURIComponent("Inquiry from " + company) + "&body=" +
          encodeURIComponent("Company: " + company + "\nCountry: " + country + "\n\n" + message);
        window.location.href = mailto;
        if (statusBox) {
          statusBox.hidden = false;
          statusBox.textContent = "Opening your email app… if nothing happens, use WhatsApp.";
        }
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
          if (msg) { msg.textContent = "Something went wrong. Please email sales@yinuoarchery.com instead."; msg.className = "edm-msg err"; }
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
        next = (path === "/" || path === "") ? "/ru/" : "/ru" + path;
      } else {
        next = (path.indexOf("/ru/") === 0) ? path.replace("/ru/", "/") : path;
      }
      window.location.href = next;
    });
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
