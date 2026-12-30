# -*- coding: utf-8 -*-
"""chatbot.js P0-1 patch: region context + lang default + currency FX + dedup + lead-ask-once."""
import io, sys, os

P = os.path.join(os.path.dirname(__file__), "assets", "js", "chatbot.js")
s = io.open(P, encoding="utf-8").read()
orig_len = len(s)
n_repl = 0

def rep(old, new, cnt=1):
    global s, n_repl
    n = s.count(old)
    assert n == cnt, "MATCH FAIL (got %d, want %d): %r" % (n, cnt, old[:100])
    s = s.replace(old, new)
    n_repl += 1

# ---- A. region context + FX + fmtPrice + dedup + leadAsk helpers (after KB decl) ----
REGION_BLOCK = r'''  var KB = null;

  /* ---------------- region context (P0-1: /de default de, /uk GBP, /us USD) ---------------- */
  function getRegion() {
    try {
      var r = window.__REGION__;
      if (r && typeof r === "object") {
        var c = String(r.code || r.region || r.market || "").toLowerCase();
        if (c) return c;
      }
    } catch (e) {}
    var m = String(location.pathname).match(/^\/(us|uk|de|fr|es|jp|au)\/?(?:[?#]|$)/i);
    if (m) return m[1].toLowerCase();
    var g = (String(location.search).match(/[?&]utm_geo=([a-zA-Z]{2})/) || [])[1];
    if (g) return g.toLowerCase();
    return null;
  }
  var REGION = getRegion();
  var REGION_LANG = { de: "de", fr: "fr", es: "es", jp: "ja", uk: "en", us: "en", au: "en" };
  var REGION_CUR = { de: "EUR", fr: "EUR", es: "EUR", jp: "JPY", uk: "GBP", us: "USD", au: "AUD" };
  function regionLang() { return (REGION && REGION_LANG[REGION]) || "en"; }
  function regionCur() { return (REGION && REGION_CUR[REGION]) || "USD"; }

  /* FX: real rates from open.er-api.com, cached 24h. Without rates we keep USD — never fake a conversion. */
  var FX = null;
  try { var _fxc = JSON.parse(localStorage.getItem("yn_fx") || "null"); if (_fxc && _fxc.r && Date.now() - _fxc.t < 864e5) FX = _fxc.r; } catch (e) {}
  function loadFX() {
    if (FX) return;
    try {
      fetch("https://open.er-api.com/v6/latest/USD").then(function (r) { return r.json(); }).then(function (j) {
        if (j && j.rates && j.rates.EUR && j.rates.GBP) {
          FX = j.rates;
          try { localStorage.setItem("yn_fx", JSON.stringify({ t: Date.now(), r: FX })); } catch (e) {}
        }
      }).catch(function () {});
    } catch (e) {}
  }
  var CUR_SYM = { GBP: "\u00a3", EUR: "\u20ac", JPY: "\u00a5", AUD: "A$" };
  function fmtPrice(range) {
    var cur = regionCur();
    if (!range || cur === "USD") return range;
    var m = String(range).match(/USD\s*([\d.,]+)\s*-\s*([\d.,]+)([\s\S]*)/i);
    if (!m) return range;
    var rate = FX && FX[cur];
    if (!rate) return range; /* FX not loaded: honest USD fallback, no invented numbers */
    var sym = CUR_SYM[cur] || (cur + " ");
    var f = function (x) { return x >= 100 ? String(Math.round(x)) : String(Math.round(x * 10) / 10); };
    var lo = parseFloat(String(m[1]).replace(/,/g, "")) * rate;
    var hi = parseFloat(String(m[2]).replace(/,/g, "")) * rate;
    return sym + f(lo) + " - " + sym + f(hi) + (m[3] || "") + " (ref. FX rate; formal quote in USD)";
  }

  /* dedupe: never repeat the previous bot message verbatim; rotate a follow-up instead */
  var _lastBotHtml = null, _fuIdx = 0, _lastLang = "en";
  var FOLLOWUPS = {
    en: ["Anything else I can help with \u2014 specs, packaging or freight?", "Want the full catalog, sample policy or a freight quote?", "I can also walk you through MOQ or private-label options."],
    de: ["Kann ich sonst noch helfen \u2014 Specs, Verpackung oder Versand?", "M\u00f6chten Sie den gesamten Katalog, Musterpolitik oder ein Versandangebot?", "Ich erkl\u00e4re gern auch MOQ oder Private-Label-Optionen."],
    es: ["\u00bfAlgo m\u00e1s? \u00bfEspecificaciones, embalaje o flete?", "\u00bfCat\u00e1logo completo, pol\u00edtica de muestras o cotizaci\u00f3n de flete?"],
    fr: ["Autre chose ? Sp\u00e9cifications, emballage ou fret ?", "Le catalogue complet, la politique d'\u00e9chantillons ou un devis fret ?"],
    pt: ["Precisa de mais algo? Especifica\u00e7\u00f5es, embalagem ou frete?", "Quer o cat\u00e1logo completo, pol\u00edtica de amostras ou cota\u00e7\u00e3o de frete?"],
    tr: ["Ba\u015fka bir \u015fey? \u00d6zellikler, paketleme veya navlun?", "Tam katalog, numune politikas\u0131 veya navlun teklifi ister misiniz?"],
    it: ["Serve altro? Specifiche, imballaggio o spedizione?", "Vuoi il catalogo completo, la politica campioni o un preventivo di spedizione?"],
    nl: ["Nog iets? Specificaties, verpakking of vracht?", "Wil je de volledige catalogus, sample-beleid of een vrachtofferte?"],
    vi: ["C\u00f2n c\u1ea7n g\u00ec n\u1eefa? Th\u00f4ng s\u1ed1, \u0111\u00f3ng g\u00f3i hay v\u1eadn chuy\u1ec3n?", "B\u1ea1n mu\u1ed1n catalog \u0111\u1ea7y \u0111\u1ee7, ch\u00ednh s\u00e1ch m\u1eabu hay b\u00e1o gi\u00e1 v\u1eadn chuy\u1ec3n?"],
    zh: ["\u8fd8\u6709\u522b\u7684\u9700\u8981\u5417\u2014\u89c4\u683c\u3001\u5305\u88c5\u8fd8\u662f\u8fd0\u8d39\uff1f", "\u8981\u4e0d\u8981\u5b8c\u6574\u76ee\u5f55\u3001\u6837\u54c1\u653f\u7b56\u6216\u8fd0\u8d39\u62a5\u4ef7\uff1f"],
    ru: ["\u0427\u0442\u043e-\u0442\u043e \u0435\u0449\u0451? \u0425\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442\u0438\u043a\u0438, \u0443\u043f\u0430\u043a\u043e\u0432\u043a\u0430 \u0438\u043b\u0438 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0430?", "\u041d\u0443\u0436\u0435\u043d \u043f\u043e\u043b\u043d\u044b\u0439 \u043a\u0430\u0442\u0430\u043b\u043e\u0433, \u043f\u043e\u043b\u0438\u0442\u0438\u043a\u0430 \u043e\u0431\u0440\u0430\u0437\u0446\u043e\u0432 \u0438\u043b\u0438 \u0440\u0430\u0441\u0447\u0451\u0442 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438?"],
    ja: ["\u307b\u304b\u3656\u306b\u3054\u7528\u4ef6\u3655\u3042\u308a\u307e\u3059\u3430\u304b? \u4ed5\u69d8\u30fb\u6357\u5305\u30fb\u8f38\u9001\u3657\u304a\u6c17\u8efd\u3655\u3069\u3046\u305e\u3002", "\u30ab\u30bf\u30ed\u30b0\u4e00\u5f0f\u30fb\u3b51\u30f3\u3d74\u898f\u5b9a\u30fb\u9001\u6599\u898b\u7a4d\u3821\u627f\u382b\u307e\u3559\u3002"],
    ko: ["\ub3c4\uc6c0\uc774 \ub354 \ud544\uc694\ud558\uc2e0\uac00\uc694? \uc0ac\uc591, \ubc14\ub2e5, \uc6b4\uc1a1 \uad00\ub828\ud574\uc11c \ubb3c\uc5b4\ubcf4\uc138\uc694.", "\uc804\uccb4 \uce74\ud0c8\ub85c\uadf8, \uc0d8\ud50c \uc815\ucc45, \uc6b4\uc1a1 \uac74\ubcf4\ub3c4 \ub4dc\ub9b4 \uc218 \uc788\uc2b5\ub2c8\ub2e4."],
    ar: ["\u0647\u0644 \u062a\u062d\u062a\u0627\u062c \u0623\u064a \u0634\u064a\u0621 \u0622\u062e\u0631\u061f \u0627\u0644\u0645\u0648\u0627\u0635\u0641\u0627\u062a \u0623\u0648 \u0627\u0644\u062a\u063a\u0644\u064a\u0641 \u0623\u0648 \u0627\u0644\u0634\u062d\u0646\u061f", "\u064a\u0645\u0643\u0646\u0646\u064a \u0623\u064a\u0636\u0627\u064b \u062a\u0632\u0648\u064a\u062f\u0643 \u0628\u0627\u0644\u0643\u062a\u0627\u0644\u0648\u062c \u0627\u0644\u0643\u0627\u0645\u0644 \u0623\u0648 \u0633\u064a\u0627\u0633\u0629 \u0627\u0644\u0639\u064a\u0646\u0627\u062a \u0623\u0648 \u0639\u0631\u0636 \u0634\u062d\u0646."]
  };
  function dedup(html, lang) {
    if (html == null) return html;
    if (html === _lastBotHtml) {
      var fu = FOLLOWUPS[lang] || FOLLOWUPS.en;
      return html + "<br><em>" + esc(fu[(_fuIdx++) % fu.length]) + "</em>";
    }
    _lastBotHtml = html;
    return html;
  }

  /* lead-ask at most ONCE per session; after ask (or refusal) never re-ask */
  function leadAsk(lang) {
    if (window._ynLeadAsked || window._ynLeadDone) return "";
    window._ynLeadAsked = true;
    return phrase("lead_ask", lang);
  }
  function refuseReply(lang) {
    var t = KB && KB.i18n && KB.i18n.refuse_ok && (KB.i18n.refuse_ok[lang] || KB.i18n.refuse_ok.en);
    return t || "No problem \u2014 I'll just answer your questions. Ask me about products, MOQ, samples or shipping anytime.";
  }
'''
rep("  var KB = null;\n", REGION_BLOCK)

# ---- B. detectLang fallback -> region default language ----
rep('''    for (var i = 0; i < LANGS.length; i++) if (LANGS[i].re.test(text)) return LANGS[i].code;
    return "en";''',
'''    for (var i = 0; i < LANGS.length; i++) if (LANGS[i].re.test(text)) return LANGS[i].code;
    return regionLang(); /* P0-1: /de page defaults to German when no language detected */''')

# ---- C. productReply: fmtPrice + leadAsk-once ----
rep('''    out.push("&nbsp;&nbsp;•&nbsp; <strong>Indicative price</strong>: " + esc(p.price_range));
    out.push(KB ? esc(KB.policy.price_note) : "Price range is indicative only; formal quotes by our sales team.");
    out.push(phrase("lead_ask", lang));''',
'''    out.push("&nbsp;&nbsp;•&nbsp; <strong>Indicative price</strong>: " + esc(fmtPrice(p.price_range)));
    out.push(KB ? esc(KB.policy.price_note) : "Price range is indicative only; formal quotes by our sales team.");
    var _laP = leadAsk(lang); if (_laP) out.push(_laP);''')

# ---- D. categoryReply: fmtPrice + leadAsk-once ----
rep('''    for (var i = 0; i < prods.length; i++) lines.push("&nbsp;&nbsp;•&nbsp; " + esc(prods[i].name) + (prods[i].model ? " (" + esc(prods[i].model) + ")" : "") + " — " + esc(prods[i].price_range));
    lines.push(phrase("lead_ask", lang));''',
'''    for (var i = 0; i < prods.length; i++) lines.push("&nbsp;&nbsp;•&nbsp; " + esc(prods[i].name) + (prods[i].model ? " (" + esc(prods[i].model) + ")" : "") + " — " + esc(fmtPrice(prods[i].price_range)));
    var _laC = leadAsk(lang); if (_laC) lines.push(_laC);''')

# ---- E. botReply: track lang ----
rep('''    var lang = detectLang(text);
    var t = text.toLowerCase();''',
'''    var lang = detectLang(text);
    _lastLang = lang;
    var t = text.toLowerCase();''')

# ---- F. refusal detection (after emoji branch, before OFF_TOPIC) ----
rep('''    // 无关信息自动过滤: 劝回产品话题
    if (OFF_TOPIC.test(text) && letters > 6) {''',
'''    // P0-1: buyer declines contact -> stop asking forever, keep answering normally
    if (text.length < 60 && (/\\b(no thanks|no thank you|not interested|stop asking|don[']?t ask me|leave me alone|i[']?m good|i am good|no need)\\b/i.test(text) || /^(no|nein|non|nya|不用|不需要|别问|不要问|别烦我)[\\s!。.，,]*$/i.test(text))) {
      window._ynLeadAsked = true;
      leadState = null;
      return esc(refuseReply(lang));
    }

    // 无关信息自动过滤: 劝回产品话题
    if (OFF_TOPIC.test(text) && letters > 6) {''')

# ---- G. moq/leadtime branch: leadAsk-once ----
rep('''      if (_parts.length < 2) _parts.push(phrase("lead_ask", lang));
      return _parts.join("<br>");''',
'''      var _laM = leadAsk(lang); if (_laM && _parts.length < 2) _parts.push(_laM);
      return _parts.join("<br>");''')

# ---- H. price branch: fmtPrice + leadAsk-once ----
rep('''      for (var i = 0; i < cats.length; i++) { if (!seen[cats[i].category]) { seen[cats[i].category] = 1; lines.push("&nbsp;&nbsp;•&nbsp; " + esc(cats[i].category) + ": " + esc(cats[i].price_range)); } }
      lines.push(phrase("lead_ask", lang));''',
'''      for (var i = 0; i < cats.length; i++) { if (!seen[cats[i].category]) { seen[cats[i].category] = 1; lines.push("&nbsp;&nbsp;•&nbsp; " + esc(cats[i].category) + ": " + esc(fmtPrice(cats[i].price_range))); } }
      var _laPr = leadAsk(lang); if (_laPr) lines.push(_laPr);''')

# ---- I. oem/sample/shipping branches: leadAsk-once (single call, cached) ----
rep('''    if (/\\boem|odm|private label|customiz|logo|packag|贴牌|代工|定制|来图|来样/i.test(t)) { queueLead(a, found, lang, "oem", null, text); return phrase("oem_answer", lang) + phrase("lead_ask", lang); }
    if (/\\bsample\\b|样品|打样|寄样|样板/i.test(t)) { queueLead(a, found, lang, "sample", null, text); return phrase("sample_answer", lang) + phrase("lead_ask", lang); }
    if (/\\bshipping|freight|logistics|sea|rail|air|incoterms|fob\\b|物流|运费|海运|发货方式|运输|到门/i.test(t)) { queueLead(a, found, lang, "shipping", null, text); return phrase("shipping_answer", lang) + phrase("lead_ask", lang); }''',
'''    if (/\\boem|odm|private label|customiz|logo|packag|贴牌|代工|定制|来图|来样/i.test(t)) { queueLead(a, found, lang, "oem", null, text); var _x1 = leadAsk(lang); return phrase("oem_answer", lang) + (_x1 ? " " + _x1 : ""); }
    if (/\\bsample\\b|样品|打样|寄样|样板/i.test(t)) { queueLead(a, found, lang, "sample", null, text); var _x2 = leadAsk(lang); return phrase("sample_answer", lang) + (_x2 ? " " + _x2 : ""); }
    if (/\\bshipping|freight|logistics|sea|rail|air|incoterms|fob\\b|物流|运费|海运|发货方式|运输|到门/i.test(t)) { queueLead(a, found, lang, "shipping", null, text); var _x3 = leadAsk(lang); return phrase("shipping_answer", lang) + (_x3 ? " " + _x3 : ""); }''')

# ---- J. payment branch ----
rep('''      return phrase("payment_answer", lang) + phrase("lead_ask", lang);
    }''',
'''      var _laPy = leadAsk(lang);
      return phrase("payment_answer", lang) + (_laPy ? " " + _laPy : "");
    }''')

# ---- K. thanks branch ----
rep('''      return phrase("thanks_answer", lang) + (window._ynLeadDone ? "" : " " + phrase("lead_ask", lang));''',
'''      var _laT = leadAsk(lang);
      return phrase("thanks_answer", lang) + (_laT ? " " + _laT : "");''')

# ---- L. default branch ----
rep('''    queueLead(a, found, lang, "general", null, text);
    var lines = [phrase("greeting", lang), window._ynLeadDone ? "" : phrase("lead_ask", lang)];
    return lines.filter(Boolean).join("<br>");''',
'''    queueLead(a, found, lang, "general", null, text);
    var lines = [phrase("greeting", lang), leadAsk(lang)];
    return lines.filter(Boolean).join("<br>");''')

# ---- M. send(): dedup wrap ----
rep('''      var r = botReply(v);
      if (r) pushMsg("bot", r);''',
'''      var r = dedup(botReply(v), _lastLang);
      if (r) pushMsg("bot", r);''')

# ---- N. greeting language: region default ----
rep('''        setTimeout(function () { pushMsg("bot", esc(phrase("greeting", "en"))); }, 400);''',
'''        setTimeout(function () { pushMsg("bot", esc(phrase("greeting", regionLang()))); }, 400);''')

# ---- O. ASSET prefix: infer from own script src (works on /us /uk /de, 404, any path) ----
rep('''  // asset prefix: pages under /products/ need ../assets/
  var ASSET = /\\/products\\/[^/]*\\.html$/.test(location.pathname) ? "../assets/" : "assets/";''',
'''  // asset prefix: infer from this script's own src so /us /uk /de, 404 and any depth all resolve
  var ASSET = "assets/";
  try { var _me = document.currentScript && document.currentScript.src; if (_me) ASSET = _me.replace(/js\\/chatbot\\.js.*$/, ""); } catch (e) {}''')

# ---- P. boot: preload FX ----
rep('''  function boot() { injectCSS(); build(); }''',
'''  function boot() { injectCSS(); build(); loadFX(); }''')

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("OK: %d replacements, %d -> %d bytes" % (n_repl, orig_len, len(s)))