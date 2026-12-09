"""Decision-dossier exports, built ONLY from archived results (no recomputation).

    python -m vericlaim.export            -> results/exports/<claim_id>.json and <claim_id>.pdf for every archived run

Inputs per claim: results/runs/<claim_id>/{decision.json, evidence_store.json, decision_record.json}.
The one-page PDF is distinct from the official report. It shows: identifier, policy, dates, decision, route,
eligible amount, fraud score and signals, cited evidences and clauses, audit fingerprint, timestamp, and the
mention that the prototype works on synthetic data and is not a real insurance decision.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "results" / "runs"
OUT = ROOT / "results" / "exports"
MENTION = "Prototype sur données synthétiques : ne constitue pas une décision d'assurance réelle."


def load_archive(claim_id: str, runs: Path = RUNS) -> dict:
    d = runs / claim_id
    return {"decision": json.loads((d / "decision.json").read_text(encoding="utf-8")),
            "evidence_store": json.loads((d / "evidence_store.json").read_text(encoding="utf-8")),
            "record": json.loads((d / "decision_record.json").read_text(encoding="utf-8"))}


def dossier(claim_id: str, runs: Path = RUNS, exported_at: str | None = None) -> dict:
    a = load_archive(claim_id, runs)
    return {"claim_id": claim_id, "exported_at": exported_at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "mention": MENTION, "decision": a["decision"], "evidence_store": a["evidence_store"],
            "audit": {k: a["record"][k] for k in ("evidence_store_sha256", "canonicalization", "purpose")},
            "source": f"results/runs/{claim_id}/ (archived results, no recomputation)"}


def _facts(store: dict) -> dict:
    by = {}
    for e in store["evidences"]:
        by.setdefault(e.get("attributes", {}).get("kind"), e)
    g = lambda k, f: (by.get(k) or {}).get("attributes", {}).get(f)  # noqa: E731
    return {"policy_id": g("policy_coverage", "policy_id"), "product": g("policy_coverage", "product"),
            "coverage": ", ".join(g("policy_coverage", "coverage") or []),
            "effective_from": g("policy_window", "effective_from"), "effective_to": g("policy_window", "effective_to"),
            "incident_date": g("incident_date", "incident_date"), "estimate_date": g("estimate_date", "estimate_date"),
            "declared_at": g("declared_at", "declared_at")}


def write_pdf(d: dict, path: Path) -> Path:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    ss = getSampleStyleSheet()
    P = ParagraphStyle("p", parent=ss["BodyText"], fontSize=8.2, leading=10.2, spaceAfter=2)
    H = ParagraphStyle("h", parent=ss["Heading2"], fontSize=10.5, spaceBefore=5, spaceAfter=3, textColor=colors.HexColor("#1d3557"))
    T = ParagraphStyle("t", parent=ss["Title"], fontSize=15, spaceAfter=2)
    esc = lambda s: str(s if s is not None else "—").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")  # noqa: E731
    dec, store, f = d["decision"], d["evidence_store"], _facts(d["evidence_store"])

    def table(rows, widths):
        t = Table([[Paragraph(esc(c) if not isinstance(c, Paragraph) else c, P) if not isinstance(c, Paragraph) else c
                    for c in r] for r in rows], colWidths=widths)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#b8c4d0")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef2f6")),
                               ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                               ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]))
        return t

    s = [Paragraph(f"Dossier de décision {esc(d['claim_id'])}", T),
         Paragraph(f"VeriClaim · équipe Softmax · export du {esc(d['exported_at'])} (UTC) · source : {esc(d['source'])}", P),
         Paragraph(f"<b>{esc(MENTION)}</b> Un signal de fraude n'est pas une preuve de fraude (C-04).", P),
         Paragraph("Décision", H),
         table([["décision", dec["decision"]], ["routage", dec["route"]],
                ["montant éligible", f"{dec['eligible_amount_eur']:g} EUR" if dec.get("eligible_amount_eur") is not None else "—"],
                ["confiance", dec["confidence"]], ["revue humaine", "oui" if dec["needs_human_review"] else "non"],
                ["explication", dec["explanation"]]], [3.2 * cm, 14.2 * cm]),
         Paragraph("Police et dates (EvidenceStore)", H),
         table([["police", f"{f['policy_id'] or '—'} ({f['product'] or 'produit inconnu'}) · garanties : {f['coverage'] or '—'}"],
                ["validité", f"{f['effective_from'] or '—'} → {f['effective_to'] or '—'}"],
                ["sinistre / devis / déclaration", f"{f['incident_date'] or '—'} / {f['estimate_date'] or '—'} / {f['declared_at'] or '—'}"]],
               [3.2 * cm, 14.2 * cm]),
         Paragraph("Risque de fraude", H),
         table([["score", f"{dec['fraud_score']} (risque {dec['fraud_risk']})"],
                ["signaux", "; ".join(store["fraud"]["signals"]) or "aucun"]], [3.2 * cm, 14.2 * cm]),
         Paragraph("Preuves et clauses citées", H)]
    evs = {e["evidence_id"]: e for e in store["evidences"]}
    rows = [["citation", "source", "affirmation"]]
    for c in dec["citations"]:
        e = evs.get(c if c.startswith("ev-") else "ev-clause-" + c.lower())
        claim = (e or {}).get("claim", "—")
        rows.append([c, (e or {}).get("source_type", "—"), claim if len(claim) <= 150 else claim[:147] + "…"])
    s.append(table(rows, [3.6 * cm, 1.6 * cm, 12.2 * cm]))
    s += [Paragraph("Empreinte d'audit", H),
          Paragraph(f"SHA-256 de l'EvidenceStore canonique : <font face='Courier'>{esc(d['audit']['evidence_store_sha256'])}</font>", P),
          Paragraph(f"Canonicalisation : {esc(d['audit']['canonicalization'])}. But : {esc(d['audit']['purpose'])}.", P)]
    path.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(path), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.4 * cm,
                      bottomMargin=1.4 * cm, title=f"Dossier de décision {d['claim_id']}", author="VeriClaim - Softmax").build(s)
    return path


def export(claim_id: str, runs: Path = RUNS, out: Path = OUT) -> tuple[Path, Path]:
    d = dossier(claim_id, runs)
    out.mkdir(parents=True, exist_ok=True)
    j = out / f"{claim_id}.json"
    j.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    return j, write_pdf(d, out / f"{claim_id}.pdf")


def main() -> None:
    from pypdf import PdfReader
    for d in sorted(p for p in RUNS.iterdir() if (p / "decision_record.json").exists()):
        j, pdf = export(d.name)
        print(f"{d.name:14s} -> {j.relative_to(ROOT)} , {pdf.relative_to(ROOT)} ({len(PdfReader(str(pdf)).pages)} page)")


if __name__ == "__main__":
    main()
