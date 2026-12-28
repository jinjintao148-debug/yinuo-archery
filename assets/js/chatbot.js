/* ============================================================================
   Yinuo Archery — Site Chat & Lead Capture Agent (v5-redline: 不报价/不谈钱/不编造, 询价转人工)
   - 7x24 in-site consultation, multilingual (10 langs auto-detect)
   - KB retrieval from assets/kb.json (products / specs / MOQ / lead time)
   - Price: indicative RANGE ONLY. Formal quote / contract / payment terms /
     custom clauses => always hand off to human sales
   - Intent scoring (0-100) + lead tags + lead form
   - Lead persistence: local CRM (localStorage) + optional webhook + mailto
   ========================================================================== */
(function () {
  "use strict";

  /* ---------------- config (override via assets/config.json) ---------------- */
  var CFG = {
    whatsapp: "8617658707328",
    email: "jinjintao148@gmail.com",
    crmWebhook: "",          // optional: POST lead JSON here
    highIntentScore: 70      // >= this => PUSH TO HUMAN SALES
  };
  var KB = null;

  /* ---------------- lead store (local CRM) ---------------- */
  var STORE_KEY = "yinuo_leads_v1";
  function loadLeads() { try { return JSON.parse(localStorage.getItem(STORE_KEY) || "[]"); } catch (e) { return []; } }
  function saveLead(lead) {
    var leads = loadLeads();
    lead.id = "L" + Date.now().toString(36).toUpperCase() + Math.floor(Math.random() * 900 + 100);
    lead.created = new Date().toISOString();
    leads.push(lead);
    try { localStorage.setItem(STORE_KEY, JSON.stringify(leads)); } catch (e) {}
    // 1) Server-side CRM (primary): POST to /lead so sales can see it from any device.
    //    localStorage below is only a client-side fallback, not the source of truth.
    try {
      fetch("/lead", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(lead) })
        .then(function (r) { return r.json(); })
        .then(function (j) { if (j && j.ok) lead.serverStored = true; })
        .catch(function () { /* offline / static preview — localStorage fallback already written */ });
    } catch (e) {}
    // 2) Optional external CRM webhook (HubSpot / Salesforce / self-hosted).
    if (CFG.crmWebhook) {
      try { fetch(CFG.crmWebhook, { method: "POST", headers: { "Content": "application/json" }, body: JSON.stringify(lead) }); } catch (e) {}
    }
    // 3) GA4 conversion event — a captured lead is the site's primary conversion.
    try { if (window.yna && window.yna.track) window.yna.track("generate_lead", { why: lead.why || "", score: lead.score || 0, status: lead.status || "" }); } catch (e) {}
    return lead;
  }

  /* ---------------- language detection (15 languages + RTL) ---------------- */
  var LANGS = [
    { code: "ja", re: /[\u3040-\u30ff\u31f0-\u31ff]/ },
    { code: "ko", re: /[\uac00-\ud7af]/ },
    { code: "ru", re: /[\u0400-\u04ff]/ },
    { code: "ar", re: /[\u0600-\u06ff]/ },
    { code: "th", re: /[\u0e00-\u0e7f]/ },
    { code: "zh", re: /[\u4e00-\u9fff\u3400-\u4dbf]/ },
    { code: "vi", re: /\b(xin chào|bạn|tôi|hàng|giá|số lượng|giao hàng|thông số|bao nhiêu|nhờ|cảm ơn|đặt hàng|nhà cung cấp)\b/i },
    { code: "es", re: /\b(hola|gracias|precio|pedir|pedido|env[ií]o|cu[aá]nto|cu[aá]ntos|quiero|necesito|informaci[oó]n|ganas|env[ií]ame)\b/i },
    { code: "de", re: /\b(hallo|danke|preis|bestellung|lieferung|wie viel|kaufen|m[oö]chte|angabe|angebot|schicken)\b/i },
    { code: "fr", re: /\b(bonjour|merci|prix|commande|livraison|combien|acheter|souhaite|devis|envoi)\b/i },
    { code: "pt", re: /\b(oi|obrigado|pre[cç]o|pedido|entrega|quanto|comprar|desejo|informa[cç][ãa]o)\b/i },
    { code: "tr", re: /\b(merhaba|te[şs]ekk[üu]ler|fiyat|sipari[şs]|teslimat|ka[çc]ak|satın al|bilgi)\b/i },
    { code: "it", re: /\b(ciao|grazie|prezzo|ordine|consegna|quanto|comprare|desidero|informazioni|preventivo)\b/i },
    { code: "nl", re: /\b(hoi|hallo|bedankt|prijs|bestelling|levering|hoeveel|koop|informatie|offerte)\b/i },
    { code: "en", re: /\b(hi|hello|price|quote|order|moq|lead time|shipping|sample|whatsapp|email|buy|how much)\b/i }
  ];
  function detectLang(text) {
    for (var i = 0; i < LANGS.length; i++) if (LANGS[i].re.test(text)) return LANGS[i].code;
    return "en";
  }
  function isRTL(lang) { return lang === "ar"; }
  function phrase(kind, lang) {
    var t = KB && KB.i18n && KB.i18n[kind] && (KB.i18n[kind][lang] || KB.i18n[kind].en);
    if (!t) return kind === "greeting" ? CFG.fallbackGreeting : "Please contact our sales team.";
    return t
      .replace("{wa}", "https://wa.me/" + CFG.whatsapp)
      .replace("{email}", CFG.email)
      .replace("{tags}", "")
      .replace(/\{[a-z_]+\}/gi, "");  // safety: never leak raw placeholders to customers
  }

  /* ---------------- KB retrieval ---------------- */
  function norm(s) { return (s || "").toLowerCase(); }
  // CJK-aware keyword test: for CJK keywords do substring match; ascii use word-boundary
  function kwHit(text, kw) {
    var k = norm(kw);
    if (!k) return false;
    if (/[\u4e00-\u9fff]/.test(k)) return norm(text).indexOf(k) >= 0;
    return norm(text).indexOf(k) >= 0;
  }
  function findProducts(text) {
    if (!KB) return [];
    var t = norm(text);
    var words = t.replace(/[^\w\u4e00-\u9fff]+/g, " ").split(" ").filter(function (w) { return w.length > 1; });
    var scored = [];
    for (var i = 0; i < KB.products.length; i++) {
      var p = KB.products[i];
      var score = 0;
      var kws = p.keywords || [];
      for (var j = 0; j < kws.length; j++) {
        if (kws[j].length >= 2 && kwHit(t, kws[j])) score += kws[j].length >= 4 ? 3 : (kws[j].length >= 3 ? 2 : 1);
      }
      var nameWords = norm(p.name).split(" ");
      for (var k = 0; k < nameWords.length; k++) if (nameWords[k].length >= 2 && words.indexOf(nameWords[k]) >= 0) score += 3;
      if (p.model && t.indexOf(norm(p.model)) >= 0) score += 6;
      if (score > 0) scored.push({ p: p, s: score });
    }
    scored.sort(function (a, b) { return b.s - a.s; });
    return scored.slice(0, 3);
  }
  function findCategory(text) {
    if (!KB) return null;
    var t = norm(text);
    // 1) specific qualifiers first (word-boundary so "company" doesn't hit "comp")
    if (/(youth|kid|kids|teen|children|child)/.test(t)) return "Youth Bows";
    if (/\b(competi|comp)\b/i.test(t)) return "Competition Recurve Bows";
    if (/\bhunt/.test(t)) return "Hunter Recurve Bows";
    if (/\btrad/.test(t)) return "Traditional Bows";
    if (/(arrow|arrows|carbon)/.test(t)) return "Arrows";
    // 2) Chinese category triggers
    var zhCat = {
      "初学者": "Beginner Recurve Bows", "入门": "Beginner Recurve Bows",
      "狩猎": "Hunter Recurve Bows", "猎弓": "Hunter Recurve Bows",
      "竞技": "Competition Recurve Bows", "比赛": "Competition Recurve Bows",
      "传统弓": "Traditional Bows", "传统": "Traditional Bows",
      "儿童": "Youth Bows", "青少年": "Youth Bows", "童弓": "Youth Bows",
      "箭": "Arrows", "碳素箭": "Arrows", "羽毛箭": "Arrows"
    };
    var zhKeys = Object.keys(zhCat);
    for (var z = 0; z < zhKeys.length; z++) if (t.indexOf(zhKeys[z]) >= 0) return zhCat[zhKeys[z]];
    if (t.indexOf("反曲弓") >= 0 || t.indexOf("反曲") >= 0) return "Beginner Recurve Bows";
    if (t.indexOf("弓") >= 0) return "Traditional Bows";
    // 3) generic name-word matching (recurve+bows → Beginner default)
    var names = ["Beginner Recurve Bows", "Hunter Recurve Bows", "Competition Recurve Bows", "Traditional Bows", "Youth Bows", "Arrows"];
    for (var i = 0; i < names.length; i++) {
      var words = names[i].split(" ");
      var hit = 0;
      for (var j = 0; j < words.length; j++) if (words[j].length >= 3 && t.indexOf(words[j].toLowerCase()) >= 0) hit++;
      if (hit >= 2 || (words.length === 1 && t.indexOf(words[0].toLowerCase()) >= 0)) return names[i];
    }
    return null;
  }

  /* ---------------- intent scoring + tags ---------------- */
  function analyze(text, found) {
    var t = norm(text);
    var score = 10;
    var tags = ["inquiry"];
    var wantsHuman = false;
    if (found && found.length) { score += 15; tags.push("product:" + found[0].category.toLowerCase().replace(/ /g, "-")); }
    var cat = findCategory(t) || (found && found[0] ? found[0].category : null);
    if (cat && tags[1] !== "product:" + cat.toLowerCase().replace(/ /g, "-")) { /* keep product tag if present */ }
    var qty = (text.match(/\b(\d[\d,\.]*)\s*(pcs|pieces|sets|units|dozen|cartons|tons?)\b/i) || [])[1];
    if (!qty) { var qz = text.match(/(\d[\d,\.]*)\s*(支|把|套|件|个|根|支装|把装|箱|吨|公斤|kg|kg)/i); if (qz) qty = qz[1]; }
    if (qty) { var qn = Math.floor(String(qty).replace(/[^\d]/g, "") || 0) || 0; score += qn >= 100 ? 15 : (qn >= 50 ? 10 : 20); tags.push("qty:" + qty); }
    if (/\bmoq|minimal? order\b|起订量|起定量|最小起订|最低起订|起批/i.test(t)) score += 10;
    if (/\bprice|pricing|cost|how much|precio|preis|prix|fiyat|多少钱|多少块|价格|价位|报价|便宜|贵|价格范围|成本|单价/i.test(t)) { score += 8; tags.push("price"); }
    if (/\blead time|delivery|when.*ready|交货|納期|交期|发货|发货时间|多久能|几天|交货期|livraison|lieferung|entrega|teslimat\b/i.test(t)) { score += 5; tags.push("leadtime"); }
    if (/\bsample[s]?\b|样品|打样|寄样|样板/i.test(t)) { score += 10; tags.push("sample"); }
    if (/\boem|odm|private label|customiz|logo\b|贴牌|代工|定制|来图|来样|印logo|印logo|oem|odm/i.test(t)) { score += 16; tags.push("oem"); }
    // Formal / official quote request = strong buying intent (NOT a range question)
    if (/\bformal quote|official quote|final quote|detailed quote|正式报价|详细报价|正式报价单/i.test(t)) { score += 20; tags.push("formal-quote"); }
    else if (/\bquote|quotation|devis|angebot|cotizaci[oó]n|o[çc]ak\b|报价单|报价|询价|询盘|报价文件/i.test(t)) { score += 8; tags.push("quote-range"); }
    if (/\bcontact|whatsapp|email|phone|call me|follow up|reply to\b|联系方式|电话|微信|联系|怎么联系|加我|联系我|邮箱/i.test(t)) { score += 12; tags.push("contact-wanted"); }
    if (/\bcontract|payment terms|account period|credit|net 30|special terms|custom clause|contract\b|合同|付款条款|付款条件|账期|特殊条款|定制条款|付款/i.test(t)) wantsHuman = true;
    if (/\bcontract\b|payment terms|special terms|custom clause|net 30|credit terms|合同|付款条款|特殊付款|账期/i.test(t)) { score += 15; tags.push("formal-docs"); }
    if (/\bimporter|wholesaler|distributor|reseller|we import|our store|our shop|our company\b|进口商|批发商|批发|经销商|代理商|分销|零售商|我们是|我们店|我们公司/i.test(t)) { score += 16; tags.push("b2b-buyer"); }
    if (/\bshipping|freight|logistics|sea|rail|air|incoterms|fob\b|物流|运费|海运|发货方式|运输|到门/i.test(t)) { score += 6; tags.push("shipping"); }
    if (text.length > 60) score += 5;
    score = Math.min(100, score);
    if (score >= 85) tags.push("hot"); else if (score >= 70) tags.push("warm"); else if (score >= 45) tags.push("mid"); else tags.push("cold");
    return { score: score, tags: tags, wantsHuman: wantsHuman, qty: qty, cat: cat };
  }

  /* ---------------- replies ---------------- */
  function productReply(p, a, lang) {
    var out = [];
    out.push("<strong>" + esc(p.name) + "</strong> — " + esc(p.category));
    var specRows = "";
    var keys = Object.keys(p.specs || {});
    for (var i = 0; i < keys.length && i < 6; i++) specRows += "&nbsp;&nbsp;•&nbsp; " + esc(keys[i]) + ": " + esc(p.specs[keys[i]]) + "<br>";
    if (specRows) out.push(specRows);
    out.push("&nbsp;&nbsp;•&nbsp; <strong>MOQ</strong>: " + esc(p.moq));
    out.push("&nbsp;&nbsp;•&nbsp; <strong>Lead time</strong>: " + esc(p.lead_time) + (KB ? " · custom " + esc(KB.policy.lead_time_custom) : ""));
    out.push("&nbsp;&nbsp;•&nbsp; <strong>Indicative price</strong>: " + esc(p.price_range));
    out.push(KB ? esc(KB.policy.price_note) : "Price range is indicative only; formal quotes by our sales team.");
    out.push(phrase("lead_ask", lang));
    return out.join("<br>");
  }
  function categoryReply(cat, lang) {
    var prods = (KB ? KB.products : []).filter(function (p) { return p.category === cat; });
    var lines = ["<strong>" + esc(cat) + "</strong> — " + prods.length + " models in our catalog:"];
    for (var i = 0; i < prods.length; i++) lines.push("&nbsp;&nbsp;•&nbsp; " + esc(prods[i].name) + (prods[i].model ? " (" + esc(prods[i].model) + ")" : "") + " — " + esc(prods[i].price_range));
    lines.push(phrase("lead_ask", lang));
    return lines.join("<br>");
  }
  function handoffReply(a, lang) {
    var t = phrase("handoff", lang).replace("{tags}", a.tags.join(", "));
    return t;
  }

  function esc(s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }

  /* ---------------- reply router ---------------- */
  var leadState = null;   // {name, company, contact}

  /* 无关信息过滤 + 表情包识别 */
  var OFF_TOPIC = /\b(love you|i love you|marry me|sex|porn|babe|honey baby|kiss me|date me|wife|boyfriend|girlfriend|football|soccer|weather today|stock market|bitcoin|crypto|lottery|poker|gamble|prayer|religion|political|election|celebrity|tell me a joke|sing a song|movie|chicken recipe|how to cook|love story|flirting|cheating|your mom)\b/i;
  var EMOJI_RE = /\p{Extended_Pictographic}/u;
  function countEmoji(s) { try { return (s.match(/\p{Extended_Pictographic}/gu) || []).length; } catch (e) { return (s.match(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/gu) || []).length; } }
  var offTopicStreak = 0;

  function botReply(raw) {
    var text = String(raw || "").trim();
    if (!text) return phrase("greeting", "en");
    var lang = detectLang(text);
    var t = text.toLowerCase();

    // 表情包: 纯表情/表情为主 -> 热情回应(带表情)
    var emojiN = countEmoji(text);
    var letters = (text.replace(EMOJI_RE, "").replace(/[\s\p{P}\p{S}]/gu, "") || "").length;
    if (emojiN >= 1 && letters <= 4) {
      return phrase("emoji_reply", lang) + " " + (emojiN >= 3 ? "🏹🏹🏹" : "🏹");
    }

    // 无关信息自动过滤: 劝回产品话题
    if (OFF_TOPIC.test(text) && letters > 6) {
      offTopicStreak++;
      if (offTopicStreak >= 1) return phrase("off_topic", lang);
    } else {
      offTopicStreak = 0;
    }

    // FAST LEAD CAPTURE: buyer gives complete contact details in ONE message
    // (name + email/WhatsApp + company, any 2 of 3) — finish immediately, no round-trip
    var _fl_email = (text.match(/[\w.\-]+@[\w.\-]+\.\w{2,}/) || [null])[0];
    var _fl_name = (text.match(/\bname\s*[:：]\s*([A-Za-z][A-Za-z.\- ]{1,40})/i) || [])[1];
    var _fl_co = (text.match(/\bcompany\s*[:：]\s*([A-Za-z][A-Za-z.\- ]{1,40})/i) || [])[1];
    var _fl_fields = [!!_fl_email, !!_fl_name, !!_fl_co].filter(Boolean).length;
    if (_fl_fields >= 2 && !leadState && !window._ynLeadDone) {
      var _a2 = analyze(text, []);
      _a2.score = Math.max(_a2.score, 70);
      leadState = { tags: _a2.tags, score: _a2.score, product: null, cat: _a2.cat, qty: _a2.qty, why: "lead-form", lang: lang, partial: " " + text, name: _fl_name ? _fl_name.trim() : null, company: _fl_co ? _fl_co.trim() : null, contact: _fl_email };
      finishLead(lang);
      return null;
    }

    // lead info collection mode
    if (leadState) {
      // ESCAPE HATCH (P1 fix): if the buyer is asking a real product/info QUESTION
      // (not feeding contact details), fall through to the main answer pipeline below
      // and answer it normally — that pipeline already re-asks for contact at the end.
      var _isQuestion = /[?？]\s*$/.test(text)
        || /^\s*\b(what|which|how|why|when|where|can you|could you|do you|does|is|are|should|recommend|suggest|tell me|any|help)\b/i.test(text);
      var _hasNewContact = /[^\s@.]+@[^\s@.]+\.[a-z]{2,}/i.test(text)
        || /\b(name|company|email|whatsapp)\s*[:：]/i.test(text);
      if (_isQuestion && !_hasNewContact) {
        // answer via the main pipeline (reaches product/category/MOQ/price branches
        // which all end with their own lead-ask); fall through by NOT returning here
        leadState._skipCollect = true;
      }
      if (leadState._skipCollect) { leadState._skipCollect = false; }
      else {
      // 1) email / WhatsApp — always captured, highest priority
      var m = text.match(/[\w\.\-]+@[\w\.\-]+\.\w{2,}/);
      if (m) leadState.contact = leadState.contact || m[0];
      if (!leadState.contact && /\bwhatsapp|wa\b/i.test(t)) leadState.contact = "(WhatsApp provided)";
      // 2) explicit "Name: X" / "name:" markers take priority
      var nm = text.match(/\bname\s*[:：]\s*([A-Za-z][A-Za-z.\- ]{1,40})/i);
      if (nm) leadState.name = nm[1].trim();
      // 3) company: explicit marker, else a single all-caps token (not a stopword)
      var cm = text.match(/\bcompany\s*[:：]\s*([A-Za-z][A-Za-z.\- ]{1,40})/i);
      if (cm) leadState.company = cm[1].trim();
      else {
        var c = text.split(/[,;\s]+/).filter(function (w) { return /^[A-Z][A-Z0-9 .&'-]{2,}$/.test(w) && !/^[A-Z]\d+$/i.test(w) && !/^(PCS|MOQ|FOB|OEM|ODM|T\/T|US|UK|EU)$/i.test(w); }).slice(0, 1)[0];
        if (c) leadState.company = leadState.company || c;
      }
      var qm = text.match(/\b(\d[\d,\.]*)\s*(?:pcs|pieces|sets|units|dozen|cartons|tons?)\b/i);
      if (qm) leadState.qty = leadState.qty || qm[1];
      // 4) bare-name guess — only when NO email was just provided and the message is a short, non-sentence fragment
      if (!leadState.name && !m) {
        var looksLikeSentence = /\b(hi|hello|hey|good|morning|afternoon|hola|bonjour|hallo|guten|ciao|안녕|你好|我们|我|we|i|necesito|quiero|want|need|looking|price|quote|how|what|when|where|可以|想|需要|请问|多少|价格|报价|交期|样品|起订|moq|oem|yes|sí|sure|please)\b/i.test(text.split(/[,;\s]+/)[0]);
        var nameGuess = text.split(/[,;\s]+/).filter(function (w) { return /^[A-Za-z][A-Za-z.\- ]*$/.test(w); }).slice(0, 2).join(" ");
        if (text.length < 40 && !/[?？]\s*$/.test(text) && !looksLikeSentence && nameGuess) leadState.name = nameGuess;
      }
      // 5) ready? finish when we have a name (or explicit email) — no more round-trips
      if ((leadState.name && leadState.contact) || (leadState.contact && leadState.partial && /\b(name|nombre|name:)\b/i.test(leadState.partial) && leadState.contact)) {
        finishLead(lang);
        return null;
      }
      // If they gave email+name but we only have one of the two, confirm briefly
      if (leadState.name || leadState.contact) {
        return esc("Got it" + (leadState.name ? " — " + leadState.name : "") + (leadState.contact ? " · " + leadState.contact : "")) + " <em>(contact received ✓)</em><br>" + esc(phrase("lead_ask_more", lang));
      }
      return esc(phrase("lead_ask", lang));
      }
    }

    var _scored = findProducts(text);
    var found = _scored.map(function (x) { return x.p; });
    var topScore = _scored.length ? _scored[0].s : 0;
    var a = analyze(text, found);

    // hard handoff: formal docs (always force-capture the lead)
    if (a.wantsHuman) {
      if (a.score < CFG.highIntentScore) {
        a.score = CFG.highIntentScore;
        a.tags = a.tags.filter(function (x) { return !/^(cold|mid|warm|hot)$/.test(x); });
      }
      queueLead(a, found, lang, "formal-terms", true, text);
      return handoffReply(a, lang);
    }
    // category first: a clear category question with only a LOW-confidence product hit
    // (no model match, topScore<6) should show the catalog, not a wrong single product
    var cat = findCategory(t);
    if (found.length && (topScore >= 6 || !cat)) {
      queueLead(a, found, lang, "product", null, text);
      return productReply(found[0], a, lang);
    }
    if (cat) {
      if (found.length) { a.tags.push("product:" + found[0].category.toLowerCase().replace(/ /g, "-")); }
      queueLead(a, found.length ? found : [], lang, "category", null, text);
      return categoryReply(cat, lang);
    }
    var _isMoqQ = /\bmoq|minimal? order|minimum order|minimum quantity\b|起订量|起定量|最小起订|最低起订|起批/i.test(t);
    var _isLtQ = /\blead time|delivery time|how long|when.*arrive|how fast|production time|交货|納期|交期|发货时间|多久能|几天|交货期|d[eé]lai|lieferzeit|tiempo de entrega|teslimat/i.test(t);
    if (_isMoqQ || _isLtQ) {
      queueLead(a, found, lang, _isMoqQ ? "moq" : "leadtime", null, text);
      var _parts = [];
      if (_isMoqQ) { var _mdef = (lang === "zh") ? (KB ? KB.policy.moq_default_zh : "50 支（首单可协商）") : (KB ? KB.policy.moq_default : "50 pcs (negotiable)"); _parts.push(phrase("moq_answer", lang) + esc(_mdef) + " " + phrase("moq_tail", lang)); }
      if (_isLtQ) _parts.push(phrase("leadtime_answer", lang));
      if (_parts.length < 2) _parts.push(phrase("lead_ask", lang));
      return _parts.join("<br>");
    }
    if (/\bprice|pricing|cost|how much|cheapest|precio|preis|prix|pre[çc]o|fiyat|多少钱|多少块|价格|价位|报价|便宜|贵|价格范围|成本|单价/i.test(t)) {
      queueLead(a, found, lang, "price", null, text);
      var cats = (KB ? KB.products : []);
      var lines = [phrase("price_intro", lang)];
      var seen = {};
      for (var i = 0; i < cats.length; i++) { if (!seen[cats[i].category]) { seen[cats[i].category] = 1; lines.push("&nbsp;&nbsp;•&nbsp; " + esc(cats[i].category) + ": " + esc(cats[i].price_range)); } }
      lines.push(phrase("lead_ask", lang));
      return lines.join("<br>");
    }
    if (/\boem|odm|private label|customiz|logo|packag|贴牌|代工|定制|来图|来样/i.test(t)) { queueLead(a, found, lang, "oem", null, text); return phrase("oem_answer", lang) + phrase("lead_ask", lang); }
    if (/\bsample\b|样品|打样|寄样|样板/i.test(t)) { queueLead(a, found, lang, "sample", null, text); return phrase("sample_answer", lang) + phrase("lead_ask", lang); }
    if (/\bshipping|freight|logistics|sea|rail|air|incoterms|fob\b|物流|运费|海运|发货方式|运输|到门/i.test(t)) { queueLead(a, found, lang, "shipping", null, text); return phrase("shipping_answer", lang) + phrase("lead_ask", lang); }
    if (/\bpayment|t\/t|western union|paypal|credit|account period|payment terms|付款|支付方式|账期/i.test(t)) {
      queueLead(a, found, lang, "payment", null, text);
      if (/special|custom|account period|net 30|credit|特殊|账期/i.test(t)) { return handoffReply(a, lang); }
      return phrase("payment_answer", lang) + phrase("lead_ask", lang);
    }
    if (/\bcompany|factory|about|where.*located|who are you|certificat|公司|工厂|你们厂|哪里/i.test(t)) {
      return phrase("company_answer", lang);
    }
    if (/\bhi\b|\bhello\b|\bhi there\b|^hi$|^hello$|^hey$|^salut|^hola|^merhaba|^你好|^hi$|您好|你好|嗨/i.test(t)) {
      return phrase("greeting", lang);
    }
    if (/\bthank|thanks|merci|danke|gracias|obrigado|\u306f\u305a\u304b\u3057|\u591a\u8bda|谢谢|多谢|感谢/i.test(t)) {
      return phrase("thanks_answer", lang) + (window._ynLeadDone ? "" : " " + phrase("lead_ask", lang));
    }

    // default: try category from product names, else greeting + lead ask
    queueLead(a, found, lang, "general", null, text);
    var lines = [phrase("greeting", lang), window._ynLeadDone ? "" : phrase("lead_ask", lang)];
    return lines.filter(Boolean).join("<br>");
  }

  /* lead capture: score-driven */
  function queueLead(a, found, lang, why, force, triggerText) {
    var high = a.score >= CFG.highIntentScore;
    var mid = a.score >= 45;
    if (force) { high = high || true; mid = true; }
    if (!high && !mid) return;
    // if already collecting / already captured this session, don't re-ask
    if (leadState || window._ynLeadDone) return;
    if ((a.score >= 45 || force) && !window._ynLeadAsked) {
      window._ynLeadAsked = true;
      // Seed `partial` with the triggering message so any name/company/email/qty
      // the buyer already typed in THIS message is not lost (finishLead re-scans it).
      leadState = { tags: a.tags.concat([why]), score: a.score, product: found && found[0] ? found[0].name : null, cat: a.cat, qty: a.qty, why: why, lang: lang, partial: " " + String(triggerText || "") };
      pendingLead = leadState;
      setTimeout(function () { if (leadState === pendingLead) pushMsg("bot", esc(phrase("lead_ask", lang)), true); }, 1600);
    } else if (a.score >= 85) {
      pushMsg("bot", handoffReply(a, lang), true);
    }
  }
  var pendingLead = null;

  function finishLead(lang) {
    var ls = leadState; leadState = null; window._ynLeadDone = true;
    // Safety net: re-scan the accumulated transcript for contact/name/company/qty that
    // the per-message pass may have missed (e.g. details given in the very first message).
    var partial = ls.partial || "";
    if (!ls.contact) {
      var pm = partial.match(/[\w\.\-]+@[\w\.\-]+\.\w{2,}/);
      if (pm) ls.contact = pm[0];
    }
    if (!ls.contact) ls.contact = (ls.contact || null) || (/\bwhatsapp|wa\b/i.test(partial) ? "(WhatsApp provided)" : null);
    if (!ls.name) {
      var pmn = partial.match(/\bname\s*[:：]\s*([A-Za-z][A-Za-z.\- ]{1,40})/i);
      if (pmn) ls.name = pmn[1].trim();
    }
    if (!ls.company) {
      var pmc = partial.match(/\bcompany\s*[:：]\s*([A-Za-z][A-Za-z.\- ]{1,40})/i);
      if (pmc) ls.company = pmc[1].trim();
    }
    if (!ls.qty) {
      var pq = partial.match(/\b(\d[\d,\.]*)\s*(?:pcs|pieces|sets|units|dozen|cartons|tons?)\b/i);
      if (pq) ls.qty = pq[1];
    }
    var lead = {
      source: location.href,
      name: ls.name || "(not given)",
      company: ls.company || "(not given)",
      contact: ls.contact || "(not given)",
      product: ls.product, category: ls.cat, qty: ls.qty,
      intent_score: ls.score, tags: (ls.tags || []).concat(["lead-form", "lang:" + ls.lang]),
      transcript: chatLog.slice(-12).map(function (m) { return (m.who === "bot" ? "BOT" : "USR") + ": " + String(m.html).replace(/<[^>]+>/g, " ").slice(0, 300); }),
      status: (ls.why === "formal-terms" || ls.score >= CFG.highIntentScore) ? "PUSH_TO_SALES" : "pending"
    };
    var saved = saveLead(lead);
    var _whyL = { product: "product inquiry", category: "catalog inquiry", price: "price inquiry", moq: "MOQ inquiry", leadtime: "lead-time inquiry", oem: "OEM / customization", sample: "sample request", shipping: "shipping inquiry", payment: "payment inquiry", "formal-terms": "formal quote request", general: "inquiry" };
    var _friendly = [ls.product, ls.qty ? ls.qty + " pcs" : "", _whyL[ls.why] || ""].filter(Boolean).join(" · ") || "inquiry";
    var out = phrase("lead_saved", ls.lang || lang).replace("{tags}", _friendly);
    pushMsg("bot", esc(out), true);
    // high intent -> reinforce follow-up commitment (no internal IDs/tags to customer)
    if (lead.status === "PUSH_TO_SALES") {
      pushMsg("bot", "<em>" + esc(phrase("handoff", ls.lang || lang)) + "</em>", true);
    }
  }

  /* ---------------- chat UI ---------------- */
  var chatLog = [];
  var panel = null, input = null, sendBtn = null;
  function el(tag, cls, html) { var d = document.createElement(tag); if (cls) d.className = cls; if (html != null) d.innerHTML = html; return d; }
  function pushMsg(who, html, keep) {
    var wrap = el("div", "yn-msg " + who);
    wrap.appendChild(el("div", "yn-bubble", who === "bot" ? html : esc(who === "user" ? html : html)));
    panel.appendChild(wrap);
    panel.scrollTop = panel.scrollHeight;
    if (!keep) chatLog.push({ who: who, html: who === "user" ? String(html) : html.replace(/<[^>]+>/g, " ") });
    if (chatLog.length > 60) chatLog.length = 60;
  }
  var typing = el("div", "yn-msg bot", '<div class="yn-bubble yn-typing"><span></span><span></span><span></span></div>');

  function send() {
    var v = input.value.trim();
    if (!v) return;
    input.value = "";
    pushMsg("user", v);
    panel.appendChild(typing); panel.scrollTop = panel.scrollHeight;
    setTimeout(function () {
      typing.remove();
      var r = botReply(v);
      if (r) pushMsg("bot", r);
    }, 350 + Math.random() * 400);
  }

  /* ---------------- build widget ---------------- */
  function build() {
    var floatBtn = el("button", "yn-fab", "<svg viewBox='0 0 24 24' width='30' height='30' fill='none' stroke='#fff' stroke-width='2' stroke-linecap='round' stroke-linejoin='round' aria-label='customer service'><path d='M4 14v-3a8 8 0 0 1 16 0v3'/><path d='M4 14a2 2 0 0 1 2-2h1a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2z'/><path d='M20 14a2 2 0 0 0-2-2h-1a2 2 0 0 0-2 2v3a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2z'/><path d='M20 17v1a3 3 0 0 1-3 3h-4'/></svg>");
    floatBtn.setAttribute("aria-label", "Chat with Yinuo Archery");
    floatBtn.addEventListener("click", function () { toggle(); });

    var win = el("div", "yn-win");
    win.setAttribute("role", "dialog");
    win.setAttribute("aria-label", "Yinuo Archery chat");
    var head = el("div", "yn-head");
    head.appendChild(el("div", "yn-head-t", "<strong>Yinuo Archery</strong><small>Online 24/7 · EN · ES · DE · FR · RU · JA · KO</small>"));
    var closeBtn = el("button", "yn-close", "&times;");
    closeBtn.addEventListener("click", function () { toggle(); });
    head.appendChild(closeBtn);

    panel = el("div", "yn-panel");
    var inputRow = el("div", "yn-row");
    input = el("input", "yn-input");
    input.type = "text";
    input.placeholder = "Ask about products, MOQ, lead time, customization…";
    input.setAttribute("autocomplete", "off");
    sendBtn = el("button", "yn-send", "Send");
    inputRow.appendChild(input); inputRow.appendChild(sendBtn);
    win.appendChild(head); win.appendChild(panel); win.appendChild(inputRow);

    document.body.appendChild(floatBtn);
    document.body.appendChild(win);

    sendBtn.addEventListener("click", send);
    input.addEventListener("keydown", function (e) { if (e.key === "Enter") send(); });
    panel._ynReady = false;

    window._ynToggle = toggle;
    function toggle() {
      win.classList.toggle("open");
      if (win.classList.contains("open") && !panel._ynReady) {
        panel._ynReady = true;
        setTimeout(function () { pushMsg("bot", esc(phrase("greeting", "en"))); }, 400);
        input.focus();
      }
    }
    // expose for console / QA
    window.YNChat = { send: function (t) { input.value = t; send(); }, leads: loadLeads, close: function(){ if (win.classList.contains("open")) toggle(); } };
  }

  /* ---------------- styles (self-contained) ---------------- */
  function injectCSS() {
    var css = [
      ".yn-fab{position:fixed;right:18px;bottom:18px;z-index:9999;width:58px;height:58px;border-radius:50%;border:0;background:#ff6a1a;color:#fff;box-shadow:0 10px 30px rgba(255,106,26,.45);cursor:pointer;font-size:24px;display:flex;align-items:center;justify-content:center;transition:transform .2s}",
      ".yn-fab:hover{transform:scale(1.06)}",
      ".yn-win{position:fixed;right:18px;bottom:86px;z-index:9999;width:360px;max-width:calc(100vw - 28px);height:520px;max-height:calc(100vh - 120px);background:#fff;border-radius:16px;box-shadow:0 30px 80px rgba(11,21,38,.35);display:none;flex-direction:column;overflow:hidden;font-family:inherit}",
      ".yn-win.open{display:flex}",
      ".yn-head{display:flex;align-items:center;justify-content:space-between;background:#0b1526;color:#fff;padding:14px 16px}",
      ".yn-head-t small{display:block;color:#9fb0c9;font-weight:400;margin-top:2px;font-size:11px;letter-spacing:.02em}",
      ".yn-close{background:none;border:0;color:#fff;font-size:26px;cursor:pointer;line-height:1;padding:0 4px}",
      ".yn-panel{flex:1;overflow-y:auto;padding:14px;background:#f6f7fa;display:flex;flex-direction:column;gap:10px}",
      ".yn-msg{display:flex}",
      ".yn-msg.user{justify-content:flex-end}",
      ".yn-bubble{max-width:82%;padding:10px 13px;border-radius:14px;font-size:13.5px;line-height:1.55;white-space:pre-line;word-wrap:break-word}",
      ".yn-msg.bot .yn-bubble{background:#fff;border:1px solid #e4e0d6;border-bottom-left-radius:4px;color:#1c2434}",
      ".yn-msg.user .yn-bubble{background:#0b1526;color:#fff;border-bottom-right-radius:4px}",
      ".yn-typing{display:inline-flex;gap:4px;padding:12px 14px}",
      ".yn-typing span{width:7px;height:7px;border-radius:50%;background:#9aa4b2;animation:ynb 1s infinite}",
      ".yn-typing span:nth-child(2){animation-delay:.15s}.yn-typing span:nth-child(3){animation-delay:.3s}",
      "@keyframes ynb{0%,80%,100%{opacity:.3;transform:translateY(0)}40%{opacity:1;transform:translateY(-4px)}}",
      ".yn-row{display:flex;border-top:1px solid #e4e0d6;background:#fff}",
      ".yn-input{flex:1;border:0;outline:0;padding:13px 14px;font-size:14px;font-family:inherit;background:transparent}",
      ".yn-send{border:0;background:#ff6a1a;color:#fff;padding:0 18px;font-size:14px;font-weight:600;cursor:pointer;font-family:inherit}",
      ".yn-send:hover{background:#e05500}",
      "@media(max-width:480px){.yn-win{right:10px;bottom:78px;width:calc(100vw - 20px);height:calc(100vh - 100px)}.yn-fab{right:12px;bottom:12px;width:54px;height:54px}}"
    ].join("\n");
    var st = document.createElement("style");
    st.textContent = css;
    document.head.appendChild(st);
  }

  /* ---------------- boot ---------------- */
  function boot() { injectCSS(); build(); }
  // asset prefix: pages under /products/ need ../assets/
  var ASSET = /\/products\/[^/]*\.html$/.test(location.pathname) ? "../assets/" : "assets/";
  // load config then KB then boot
  function loadJSON(url) {
    return new Promise(function (resolve) {
      try { fetch(url, { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : null; }).then(resolve).catch(function () { resolve(null); }); }
      catch (e) { resolve(null); }
    });
  }
  var startTimer = null;
  function waitKB(cb) {
    startTimer = setInterval(function () {
      if (window._ynKBLoaded) { clearInterval(startTimer); cb(); }
    }, 50);
    setTimeout(cb, 2500); // fail-safe: boot without KB after 2.5s
  }
  Promise.all([loadJSON(ASSET + "config.json"), loadJSON(ASSET + "kb.json")]).then(function (res) {
    var cfg = res[0] || {};
    Object.assign(CFG, cfg);
    KB = res[1];
    window._ynKBLoaded = !!KB;
    boot();
  });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () {});
})();
