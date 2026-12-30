# -*- coding: utf-8 -*-
"""P0-6: regions.json 撤下无证据承诺 (Klarna/海外仓/CE/UKCA/EN71/REACH/FCC/CPSIA/PSC)。
保留: T/T 30/70, L/C 等标准贸易条款; 海运天数; 退货政策。
诚实口径: 合规文件按目标市场提供, 需与销售确认, 不承诺具体认证。"""
import json, io, os

BASE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(BASE, "assets", "regions.json")
rj = json.load(io.open(P, encoding="utf-8"))

# 诚实认证口径 (按语言)
HONEST_CERTS = {
    "en": "Compliance documentation per export market — available on request (confirm with sales team)",
    "de": "Konformitätsdokumente je nach Zielmarkt — auf Anfrage (bitte über Vertrieb bestätigen)",
    "fr": "Documents de conformité selon marché — sur demande (à confirmer avec l'équipe commerciale)",
    "es": "Documentos de conformidad según mercado — bajo petición (confirmar con el equipo comercial)",
    "ja": "輸出先市場ごとのコンプライアンス文書 — お問い合わせください（営業でご確認）",
}
# 诚实徽章 (去掉 CE/REACH)
HONEST_BADGE = {
    "us": "Ships to 30+ countries · 10 years factory-direct",
    "uk": "Ships to 30+ countries · 10 years factory-direct",
    "de": "Lieferungen in 30+ Länder · 10 Jahre direkt ab Werk",
    "fr": "Livraisons dans 30+ pays · 10 ans direct usine",
    "es": "Envíos a 30+ países · 10 años directo de fábrica",
    "jp": "30カ国以上に輸出 · 10年工場直送",
    "au": "Factory-direct · Ships to 30+ countries",
}
# 海外仓条目关键词 (命中即删)
WH_KW = ["warehousing", "Lagerpartner", "entrepôt UE", "almacén UE", "国内配送パートナー", "ready-to-ship stock"]

def is_warehouse(s):
    return any(k.lower() in s.lower() for k in WH_KW)

def is_klarna(s):
    return "klarna" in s.lower()

log = []
for code, r in rj.items():
    lang = r.get("lang", "en")
    # 1) payment: 删 Klarna
    if "payment" in r:
        before = len(r["payment"])
        r["payment"] = [p for p in r["payment"] if not is_klarna(p)]
        removed = before - len(r["payment"])
        if removed: log.append(f"{code}: payment 删 Klarna x{removed} (剩 {len(r['payment'])})")
        # 删完只剩1条则补一条诚实口径
        if len(r["payment"]) == 1:
            extra = {
                "de": "Weitere Zahlungsbedingungen — direkt mit unserem Vertrieb",
                "fr": "Autres conditions de paiement — à convenir avec notre équipe commerciale",
                "es": "Otras condiciones de pago — a convenir con nuestro equipo comercial",
            }.get(lang, "Other payment terms — discussed with our sales team")
            r["payment"].append(extra)
            log.append(f"{code}: payment 补诚实条目")
    # 2) logistics: 删海外仓
    if "logistics" in r:
        before = len(r["logistics"])
        r["logistics"] = [l for l in r["logistics"] if not is_warehouse(l)]
        removed = before - len(r["logistics"])
        if removed: log.append(f"{code}: logistics 删海外仓 x{removed} (剩 {len(r['logistics'])})")
    # 3) trust.certs / badge
    if "trust" in r:
        r["trust"]["certs"] = HONEST_CERTS.get(lang, HONEST_CERTS["en"])
        if code in HONEST_BADGE:
            r["trust"]["badge"] = HONEST_BADGE[code]
        log.append(f"{code}: trust.certs/badge → 诚实口径")
    # 4) compliance.certs_note
    if "compliance" in r and "certs_note" in r["compliance"]:
        r["compliance"]["certs_note"] = HONEST_CERTS.get(lang, HONEST_CERTS["en"]) + "."
        log.append(f"{code}: compliance.certs_note → 诚实口径")
    # 5) hero_sub / market_desc 去 CE/REACH/EU-Compliance 字样
    for field in ["hero_sub", "market_desc"]:
        if field in r:
            s = r[field]
            orig = s
            # 常见模式替换
            s = s.replace(", CE-certified", "").replace(" CE-certified", "")
            s = s.replace("CE & REACH-konform", "exportkonforme Dokumente auf Anfrage")
            s = s.replace("CE & REACH", "export-compliant documentation on request")
            s = s.replace("CE and REACH", "export-compliant documentation on request")
            s = s.replace("CE y REACH", "documentación de conformidad según mercado")
            s = s.replace("CE・REACH準拠", "輸出先市場ごとのコンプライアンス文書をご用意")
            s = s.replace("CE/REACH準拠", "輸出先市場ごとのコンプライアンス文書をご用意")
            s = s.replace("EU-Compliance (CE/UKCA/REACH)", "export-compliant documentation on request")
            s = s.replace("Conformité UE (CE/REACH)", "Documents de conformité selon marché")
            s = s.replace("Certificación UE (CE/REACH)", "Documentos de conformidad según mercado")
            s = s.replace(" CE & REACH.", ".").replace(" CE & REACH", "")
            s = s.replace(" CE- und UKCA-Konformitätserklärungen", "Konformitätsdokumente")
            if s != orig:
                r[field] = s
                log.append(f"{code}: {field} 去认证字样")

# 写回 (保持缩进 + 非 ASCII)
io.open(P, "w", encoding="utf-8", newline="\n").write(json.dumps(rj, ensure_ascii=False, indent=2) + "\n")

# 验证
rj2 = json.load(io.open(P, encoding="utf-8"))
s = json.dumps(rj2, ensure_ascii=False)
residual = {kw: s.count(kw) for kw in ["Klarna", "warehousing", "Lager", "entrepôt", "almacén", "国内配送パートナー", "CE ", "UKCA", "EN71", "CPSIA", "REACH", "FCC", "PSC"]}
residual = {k: v for k, v in residual.items() if v > 0}
print("== 改动日志 ==")
for l in log: print(" ", l)
print("== 残留检查 ==", residual if residual else "全部清除 ✓")
print("== JSON 合法 ==", bool(rj2))