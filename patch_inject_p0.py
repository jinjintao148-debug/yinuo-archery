# -*- coding: utf-8 -*-
"""P0-1b: inject chatbot into 404/region/product-detail; fix region placeholder raw-HTML; add refuse_ok to kb.json."""
import io, os, json, sys

BASE = os.path.dirname(os.path.abspath(__file__))

def load(p): return io.open(os.path.join(BASE, p), encoding="utf-8").read()
def save(p, s): io.open(os.path.join(BASE, p), "w", encoding="utf-8", newline="\n").write(s)

def rep(s, old, new, cnt=1, tag=""):
    n = s.count(old)
    assert n == cnt, "MATCH FAIL [%s] (got %d want %d): %r" % (tag, n, cnt, old[:90])
    return s.replace(old, new)

CHAT = '<script src="/assets/js/chatbot.js" defer></script>'

# ---- 1. 404.html ----
p = "404.html"; s = load(p)
s = rep(s, '<script src="assets/js/analytics.js"></script>',
           '<script src="assets/js/analytics.js"></script>\n' + CHAT, 1, "404")
save(p, s); print("404.html: chatbot injected")

# ---- 2. product-detail.html ----
p = "product-detail.html"; s = load(p)
s = rep(s, '<script src="assets/js/analytics.js"></script>',
           '<script src="assets/js/analytics.js"></script>\n' + CHAT, 1, "pdp")
save(p, s); print("product-detail.html: chatbot injected")

# ---- 3. region.html: chatbot + placeholder fix ----
p = "templates/region.html"; s = load(p)
s = rep(s, '<script src="/assets/js/analytics.js"></script>',
           '<script src="/assets/js/analytics.js"></script>\n' + CHAT, 1, "region-chat")

# placeholder attributes: raw <span> HTML -> plain text defaults (JS overrides per region lang)
s = rep(s, """placeholder="<span class='rq-ph-name'></span>\"""", 'placeholder="Your name"', 1, "ph-name")
s = rep(s, """placeholder="<span class='rq-ph-company'></span>\"""", 'placeholder="Company"', 1, "ph-co")
s = rep(s, """placeholder="<span class='rq-ph-email'></span>\"""", 'placeholder="Work email"', 1, "ph-email")
s = rep(s, """placeholder="<span class='rq-ph-msg'></span>\"""", 'placeholder="What would you like to buy? Quantity, specs, target market…"', 1, "ph-msg")

# JS: set real .placeholder instead of filling spans
s = rep(s, """  document.querySelectorAll('.rq-ph-name').forEach(function(e){e.textContent=P.name});
  document.querySelectorAll('.rq-ph-company').forEach(function(e){e.textContent=P.company});
  document.querySelectorAll('.rq-ph-email').forEach(function(e){e.textContent=P.email});
  document.querySelectorAll('.rq-ph-msg').forEach(function(e){e.textContent=P.msg});""",
"""  // P0-4 fix: placeholders are real attributes now (no raw HTML in placeholder); set localized text via JS
  (function(){
    var f = document.getElementById('leadForm'); if (!f) return;
    var map = {'rq-ph-name':'name','rq-ph-company':'company','rq-ph-email':'email','rq-ph-msg':'message'};
    var vals = {name:P.name, company:P.company, email:P.email, message:P.msg};
    Object.keys(map).forEach(function(cls){
      var node = f.querySelector('[name="' + map[cls] + '"]');
      if (node) node.placeholder = vals[map[cls]];
    });
  })();""", 1, "ph-js")
save(p, s); print("templates/region.html: chatbot + placeholder fixed")

# ---- 4. kb.json: add refuse_ok i18n ----
p = "assets/kb.json"
kb = json.loads(load(p))
refuse = {
  "en": "No problem — I'll just answer your questions. Ask me about products, MOQ, samples or shipping anytime.",
  "de": "Kein Problem — ich beantworte einfach Ihre Fragen. Fragen Sie mich jederzeit nach Produkten, MOQ, Mustern oder Versand.",
  "es": "No hay problema: solo responderé sus preguntas. Pregúnteme por productos, MOQ, muestras o envío cuando quiera.",
  "fr": "Aucun souci — je réponds simplement à vos questions. Interrogez-moi sur les produits, le MOQ, les échantillons ou l'expédition à tout moment.",
  "pt": "Sem problema — vou apenas responder às suas perguntas. Pergunte-me sobre produtos, MOQ, amostras ou frete a qualquer momento.",
  "tr": "Sorun değil — sadece sorularınızı yanıtlayacağım. Ürünler, MOQ, numuneler veya gönderim hakkında her zaman sorabilirsiniz.",
  "it": "Nessun problema — risponderò semplicemente alle tue domande. Chiedimi di prodotti, MOQ, campioni o spedizione in qualsiasi momento.",
  "nl": "Geen probleem — ik beantwoord gewoon je vragen. Vraag me naar producten, MOQ, samples of verzending wanneer je wil.",
  "vi": "Không sao — tôi chỉ trả lời câu hỏi của bạn. Hãy hỏi tôi về sản phẩm, MOQ, mẫu hoặc vận chuyển bất cứ lúc nào.",
  "zh": "没问题——我就正常回答您的问题。产品、起订量、样品或运费，随时问我。",
  "ru": "Проблема не велика — я просто отвечу на ваши вопросы. Спрашивайте о товарах, MOQ, образцах или доставке в любое время.",
  "ja": "問題ありません——質問にはそのままお答えします。製品・MOQ・サンプル・輸送についていつでもお尋ねください。",
  "ko": "문제없습니다 — 질문에는 그대로 답변해 드립니다. 제품, MOQ, 샘플, 배송에 대해 언제든 물어보세요.",
  "ar": "لا مشكلة — سأجيب على أسئلتك فقط. اسألني عن المنتجات أو MOQ أو العينات أو الشحن في أي وقت."
}
assert "refuse_ok" not in kb.get("i18n", {}), "refuse_ok already exists"
kb["i18n"]["refuse_ok"] = refuse
save(p, json.dumps(kb, ensure_ascii=False, indent=2) + "\n")
print("assets/kb.json: refuse_ok added (%d langs)" % len(refuse))
print("ALL DONE")