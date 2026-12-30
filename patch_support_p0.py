# -*- coding: utf-8 -*-
"""P0-7: kb.json support section + i18n answers + chatbot branches for warranty/spares/left-hand/youth-draw/EU-compliance/DDP."""
import io, os, json, re

BASE = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE)

# ---------- 1. kb.json: add support section + i18n keys ----------
SUPPORT = {
    "warranty": {
        "en": "Every bow is inspected before shipping. Warranty terms (defect replacement process) are confirmed in writing by our sales team together with your quotation — leave your contact and we'll include them.",
        "de": "Jeder Bogen wird vor dem Versand geprüft. Die Garantiebedingungen (Prozess bei Materialfehlern) bestätigt unser Vertriebsteam schriftlich gemeinsam mit Ihrem Angebot — hinterlassen Sie Ihre Kontaktdaten, dann fügen wir sie bei.",
        "zh": "每支弓出厂前均经过检验。保修条款（缺陷更换流程）由销售团队随报价单书面确认——留下联系方式，我们会一并附上。"
    },
    "spare_parts": {
        "en": "Spare parts such as bowstrings, limbs and accessories are available for most models. Parts availability and pricing are confirmed per order by our sales team.",
        "de": "Ersatzteile wie Saiten, Schenkel und Zubehör sind für die meisten Modelle erhältlich. Verfügbarkeit und Preise bestätigt unser Vertriebsteam pro Bestellung.",
        "zh": "弓弦、弓片等备件及附件多数型号均可供应，具体可用性和价格由销售团队按订单确认。"
    },
    "left_hand": {
        "en": "Left-hand configurations can be discussed for most recurve models — tell us your hand preference and quantity, and our sales team will confirm availability.",
        "de": "Linkshand-Ausführungen können für die meisten Rekurvmodelle besprochen werden — nennen Sie uns Vorliebe und Menge, das Vertriebsteam bestätigt die Verfügbarkeit.",
        "zh": "多数反曲弓型号可讨论左手配置——请告知惯用手和数量，销售团队确认供货情况。"
    },
    "youth_draw": {
        "en": "Youth bows typically come in low draw weights — our youth series starts at 15 lb. Tell us the archer's age and current draw, and we'll recommend the right model.",
        "de": "Jungbogen haben meist geringes Zuggewicht — unsere Jugendserie beginnt bei 15 lb. Nennen Sie Alter und aktuelles Zuggewicht, wir empfehlen das passende Modell.",
        "zh": "青少年弓拉力较低——青少年系列从 15 磅起。请告知射手年龄和当前拉力，我们推荐合适型号。"
    },
    "eu_compliance": {
        "en": "For EU/UK imports we provide full English export documentation (invoice, packing list, bill of lading). Market-specific compliance documents are confirmed per order by our sales team — tell us your market and we'll flag it.",
        "de": "Für EU-/UK-Importe stellen wir vollständige englische Exportdokumente (Rechnung, Packliste, Konnossement) bereit. Marktspezifische compliance-Dokumente bestätigt das Vertriebsteam pro Bestellung — nennen Sie uns Ihren Markt.",
        "zh": "出口欧盟/英国提供全套英文单证（发票、装箱单、提单）。市场特定合规文件由销售团队按订单确认——请告知您的目标市场。"
    }
}
DDP_NOTE = {
    "en": " Freight terms (FOB / CFR / DAP / DDP) are quoted per order by our sales team based on your destination and volume.",
    "de": " Versandkostenbegriffe (FOB / CFR / DAP / DDP) werden pro Bestellung basierend auf Ziel und Menge kalkuliert.",
    "zh": " 贸易条款（FOB/CFR/DAP/DDP）由销售团队按目的地和数量逐单报价。"
}

for kp in ("assets/kb.json", "ru/assets/kb.json"):
    kb = json.load(open(kp, encoding="utf-8"))
    kb["support"] = SUPPORT
    # i18n: add answer keys (reuse support texts)
    i18n = kb.setdefault("i18n", {})
    for key, sec in (("warranty_answer", "warranty"), ("spare_answer", "spare_parts"),
                     ("lefthand_answer", "left_hand"), ("youthdraw_answer", "youth_draw"),
                     ("eucom_answer", "eu_compliance")):
        i18n[key] = dict(SUPPORT[sec])
    # shipping_answer: append DDP note
    sa = i18n.get("shipping_answer", {})
    for lg in ("en", "de", "zh"):
        note = DDP_NOTE.get(lg)
        if note and lg in sa and "DDP" not in sa[lg]:
            sa[lg] = sa[lg].rstrip() + note
    kb["version"] = "2026-12-30-chatbot-v3-support"
    json.dump(kb, io.open(kp, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print(kp, "support section added")

# ---------- 2. chatbot.js: new branches ----------
p = "assets/js/chatbot.js"
s = io.open(p, encoding="utf-8").read()

def rep(old, new, tag):
    global s
    assert old in s, "NOT FOUND: " + tag
    assert s.count(old) == 1, "MULTIPLE: " + tag
    s = s.replace(old, new, 1)
    print("  branch:", tag)

# 2a. shipping branch regex: add DDP/incoterm words
rep(r'''if (/\bshipping|freight|logistics|sea|rail|air|incoterms|fob\b|物流|运费|海运|发货方式|运输|到门/i.test(t)) { queueLead(a, found, lang, "shipping", null, text); var _x3 = leadAsk(lang); return phrase("shipping_answer", lang) + (_x3 ? " " + _x3 : ""); }''',
    r'''if (/\bshipping|freight|logistics|sea|rail|air|incoterms|fob|ddp|dap|cfr|customs|duty|duties|物流|运费|海运|发货方式|运输|到门|清关|关税|贸易条款/i.test(t)) { queueLead(a, found, lang, "shipping", null, text); var _x3 = leadAsk(lang); return phrase("shipping_answer", lang) + (_x3 ? " " + _x3 : ""); }''',
    "shipping+DDP")

# 2b. insert new branches after the shipping branch line
ship_line = re.search(r'^.*tags\.push\("shipping".*$', s, re.M).group(0)
new_branches = ship_line + '''
    if (/\\bwarrant|guarantee|defect|damaged|broken|return|replace|保修|质保|缺陷|损坏|退换/i.test(t)) { queueLead(a, found, lang, "warranty", null, text); var _x4 = leadAsk(lang); return phrase("warranty_answer", lang) + (_x4 ? " " + _x4 : ""); }
    if (/\\bspare|replacement part|bowstring only|limb replacement|accessor(y|ies) only|备件|配件|弓弦单|弓片单/i.test(t)) { queueLead(a, found, lang, "spare_parts", null, text); var _x5 = leadAsk(lang); return phrase("spare_answer", lang) + (_x5 ? " " + _x5 : ""); }
    if (/\\bleft[- ]?hand|lefty|左手|左利/i.test(t)) { queueLead(a, found, lang, "left_hand", null, text); var _x6 = leadAsk(lang); return phrase("lefthand_answer", lang) + (_x6 ? " " + _x6 : ""); }
    if (/\\byouth.*(draw|weight|lb)|(draw|weight|lb).*youth|kid.*draw|teen.*draw|青少年.*拉力|儿童.*拉力/i.test(t)) { queueLead(a, found, lang, "youth_draw", null, text); var _x7 = leadAsk(lang); return phrase("youthdraw_answer", lang) + (_x7 ? " " + _x7 : ""); }
    if (/\\bEN ?71\\b|REACH (compliance|regulation|cert)|EU complia|\\bCE mark|UKCA|compliance document|合规|认证文件|欧盟标准|欧盟认证/i.test(t)) { queueLead(a, found, lang, "eu_compliance", null, text); var _x8 = leadAsk(lang); return phrase("eucom_answer", lang) + (_x8 ? " " + _x8 : ""); }'''
rep(ship_line, new_branches, "5 new branches")

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("chatbot.js patched")