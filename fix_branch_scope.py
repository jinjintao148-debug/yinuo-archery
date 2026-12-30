# -*- coding: utf-8 -*-
"""FIX: move 5 support branches out of analyze() (wrong scope -> ReferenceError) into botReply() before product matching."""
import io

P = "assets/js/chatbot.js"
s = io.open(P, encoding="utf-8").read()
orig_len = len(s)

# ---- 1. replace the 5 buggy reply-branches inside analyze() with scoring-only lines ----
BUGGY = [
    '    if (/\\bwarrant|guarantee|defect|damaged|broken|return|replace|保修|质保|缺陷|损坏|退换/i.test(t)) { queueLead(a, found, lang, "warranty", null, text); var _x4 = leadAsk(lang); return phrase("warranty_answer", lang) + (_x4 ? " " + _x4 : ""); }\n',
    '    if (/\\bspare|replacement part|bowstring only|limb replacement|accessor(y|ies) only|备件|配件|弓弦单|弓片单/i.test(t)) { queueLead(a, found, lang, "spare_parts", null, text); var _x5 = leadAsk(lang); return phrase("spare_answer", lang) + (_x5 ? " " + _x5 : ""); }\n',
    '    if (/\\bleft[- ]?hand|lefty|左手|左利/i.test(t)) { queueLead(a, found, lang, "left_hand", null, text); var _x6 = leadAsk(lang); return phrase("lefthand_answer", lang) + (_x6 ? " " + _x6 : ""); }\n',
    '    if (/\\byouth.*(draw|weight|lb)|(draw|weight|lb).*youth|kid.*draw|teen.*draw|青少年.*拉力|儿童.*拉力/i.test(t)) { queueLead(a, found, lang, "youth_draw", null, text); var _x7 = leadAsk(lang); return phrase("youthdraw_answer", lang) + (_x7 ? " " + _x7 : ""); }\n',
    '    if (/\\bEN ?71\\b|REACH (compliance|regulation|cert)|EU complia|\\bCE mark|UKCA|compliance document|合规|认证文件|欧盟标准|欧盟认证/i.test(t)) { queueLead(a, found, lang, "eu_compliance", null, text); var _x8 = leadAsk(lang); return phrase("eucom_answer", lang) + (_x8 ? " " + _x8 : ""); }\n',
]
SCORING = (
    '    if (/\\bwarrant|guarantee|defect|damaged|broken|保修|质保|缺陷|损坏|退换|return\\s+(policy|process)/i.test(t)) { score += 8; tags.push("warranty"); }\n'
    '    if (/\\bspare|replacement\\s+part|bowstring\\s+only|limb\\s+replacement|备件|配件/i.test(t)) { score += 5; tags.push("spare"); }\n'
    '    if (/\\bleft[- ]?hand|lefty|左手|左利/i.test(t)) { score += 5; tags.push("lefthand"); }\n'
    '    if (/\\byouth.*(draw|weight|lb)|(draw|weight|lb).*youth|kid.*draw|teen.*draw|青少年.*拉力|儿童.*拉力/i.test(t)) { score += 5; tags.push("youthdraw"); }\n'
    '    if (/\\bEN ?71\\b|REACH (compliance|regulation|cert)|EU complia|\\bCE mark|UKCA|compliance document|合规|认证文件|欧盟标准|欧盟认证/i.test(t)) { score += 8; tags.push("eucom"); }\n'
)
for b in BUGGY:
    assert b in s, "buggy branch not found: " + b[40:80]
    s = s.replace(b, "", 1)
# insert scoring block where the first buggy line was (after the shipping scoring line)
SHIP_SCORE = '    if (/\\bshipping|freight|logistics|sea|rail|air|incoterms|fob\\b|物流|运费|海运|发货方式|运输|到门/i.test(t)) { score += 6; tags.push("shipping"); }\n'
assert SHIP_SCORE in s, "shipping scoring line not found"
s = s.replace(SHIP_SCORE, SHIP_SCORE + SCORING, 1)
print("analyze(): 5 reply-branches -> 5 scoring lines")

# ---- 2. insert the 5 reply branches into botReply(), BEFORE the product check ----
ANCHOR = "    // category first: a clear category question with only a LOW-confidence product hit\n"
assert ANCHOR in s, "botReply product-check anchor not found"
REPLIES = (
    "    // P0-7: support/compliance intents answered before fuzzy product matching\n"
    '    if (/\\bwarrant|guarantee|defect|damaged|broken|保修|质保|缺陷|损坏|退换|return\\s+(policy|process)/i.test(t)) { queueLead(a, found, lang, "warranty", null, text); var _sx1 = leadAsk(lang); return phrase("warranty_answer", lang) + (_sx1 ? " " + _sx1 : ""); }\n'
    '    if (/\\bspare|replacement\\s+part|bowstring\\s+only|limb\\s+replacement|备件|配件/i.test(t)) { queueLead(a, found, lang, "spare_parts", null, text); var _sx2 = leadAsk(lang); return phrase("spare_answer", lang) + (_sx2 ? " " + _sx2 : ""); }\n'
    '    if (/\\bleft[- ]?hand|lefty|左手|左利/i.test(t)) { queueLead(a, found, lang, "left_hand", null, text); var _sx3 = leadAsk(lang); return phrase("lefthand_answer", lang) + (_sx3 ? " " + _sx3 : ""); }\n'
    '    if (/\\byouth.*(draw|weight|lb)|(draw|weight|lb).*youth|kid.*draw|teen.*draw|青少年.*拉力|儿童.*拉力/i.test(t)) { queueLead(a, found, lang, "youth_draw", null, text); var _sx4 = leadAsk(lang); return phrase("youthdraw_answer", lang) + (_sx4 ? " " + _sx4 : ""); }\n'
    '    if (/\\bEN ?71\\b|REACH (compliance|regulation|cert)|EU complia|\\bCE mark|UKCA|compliance document|合规|认证文件|欧盟标准|欧盟认证/i.test(t)) { queueLead(a, found, lang, "eu_compliance", null, text); var _sx5 = leadAsk(lang); return phrase("eucom_answer", lang) + (_sx5 ? " " + _sx5 : ""); }\n'
)
s = s.replace(ANCHOR, REPLIES + ANCHOR, 1)
print("botReply(): 5 reply-branches inserted before product check")

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("done. %d -> %d chars" % (orig_len, len(s)))