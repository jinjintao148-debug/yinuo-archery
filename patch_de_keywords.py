# -*- coding: utf-8 -*-
"""Add German keywords to main chatbot branches for /de traffic (P0-7 follow-up)."""
import io

P = "assets/js/chatbot.js"
s = io.open(P, encoding="utf-8").read()

# (unique fragment to find, replacement) — each must appear exactly once
EDITS = [
    # warranty
    ("|保修|质保|缺陷|损坏|退换|return\\s+(policy|process)/i.test(t)) { queueLead(a, found, lang, \"warranty\"",
     "|保修|质保|缺陷|损坏|退换|garantie|return\\s+(policy|process)/i.test(t)) { queueLead(a, found, lang, \"warranty\""),
    # spare parts
    ("|备件|配件/i.test(t)) { queueLead(a, found, lang, \"spare_parts\"",
     "|备件|配件|ersatzteil|ersatzteile/i.test(t)) { queueLead(a, found, lang, \"spare_parts\""),
    # left hand
    ("|左手|左利/i.test(t)) { queueLead(a, found, lang, \"left_hand\"",
     "|左手|左利|linkshändig|linkshandig/i.test(t)) { queueLead(a, found, lang, \"left_hand\""),
    # youth draw
    ("|青少年.*拉力|儿童.*拉力/i.test(t)) { queueLead(a, found, lang, \"youth_draw\"",
     "|青少年.*拉力|儿童.*拉力|jugendbogen/i.test(t)) { queueLead(a, found, lang, \"youth_draw\""),
    # MOQ (target the botReply _isMoqQ line only — analyze() has a similar scoring line)
    ("var _isMoqQ = /\\bmoq|minimal? order|minimum order|minimum quantity\\b|起订量|起定量|最小起订|最低起订|起批/i.test(t)",
     "var _isMoqQ = /\\bmoq|minimal? order|minimum order|minimum quantity\\b|起订量|起定量|最小起订|最低起订|起批|minimalbestellmenge|mindestbestellmenge/i.test(t)"),
    # OEM / private label
    ("|贴牌|代工|定制|来图|来样/i.test(t)) { queueLead(a, found, lang, \"oem\"",
     "|贴牌|代工|定制|来图|来样|eigenmarke/i.test(t)) { queueLead(a, found, lang, \"oem\""),
    # sample
    ("|样品|打样|寄样|样板/i.test(t)) { queueLead(a, found, lang, \"sample\"",
     "|样品|打样|寄样|样板|muster/i.test(t)) { queueLead(a, found, lang, \"sample\""),
    # shipping
    ("|物流|运费|海运|发货方式|运输|到门|清关|关税|贸易条款/i.test(t)) { queueLead(a, found, lang, \"shipping\"",
     "|物流|运费|海运|发货方式|运输|到门|清关|关税|贸易条款|versand|lieferung|zoll/i.test(t)) { queueLead(a, found, lang, \"shipping\""),
    # payment
    ("|付款|支付方式|账期/i.test(t)) {\n      queueLead(a, found, lang, \"payment\"",
     "|付款|支付方式|账期|zahlung|zahlungsbedingungen/i.test(t)) {\n      queueLead(a, found, lang, \"payment\""),
    # company / certificate
    ("|certificat|公司|工厂|你们厂|哪里/i.test(t)) {\n      return phrase(\"company_answer\", lang);",
     "|certificat|zertifikat|公司|工厂|你们厂|哪里/i.test(t)) {\n      return phrase(\"company_answer\", lang);"),
]

n = 0
for old, new in EDITS:
    assert s.count(old) == 1, "NOT UNIQUE/FOUND (%d): %s" % (s.count(old), old[:60])
    s = s.replace(old, new, 1)
    n += 1

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("done, %d edits" % n)