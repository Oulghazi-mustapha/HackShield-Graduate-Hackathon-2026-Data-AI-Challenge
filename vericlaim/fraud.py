"""Explainable fraud aggregator (rule baseline) + feature extraction for the trained model.

Score = noisy-OR of independent signals:  score = 1 - (1 - prior) * prod_i (1 - w_i)
Each signal carries its weight, a French explanation and the evidence ids that trigger
it, so every point of score is traceable. The score is a *review priority*, not a
probability of fraud and never a proof (clause C-04).

``fraud.evaluable`` is False when the minimal material for an amount-based check is
missing (no readable repair estimate). The arbiter then reports fraud risk ``unknown``
instead of ``low``: a low score obtained for lack of information is not a verified claim.
"""
from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

from .models import EvidenceStore, FraudBlock
from .zones import COST_BANDS_EUR, SEVERITY_ORDER

PRIOR = 0.05  # residual risk: never report 0 (no certainty in either direction)

SIGNAL_WEIGHTS = {
    "estimate_predates_incident": 0.45,
    "amount_inflation_strong": 0.40,      # declared >= 2x estimate
    "amount_inflation_moderate": 0.20,    # declared in [1.3x, 2x[ estimate
    "amount_implausible_for_damage": 0.25,
    "no_visible_damage": 0.35,
    "zone_mismatch": 0.30,
    "declared_before_incident": 0.30,
    "late_declaration": 0.10,
    "document_reused_across_claims": 0.40,  # same estimate bytes in another claim
    "photo_reused_across_claims": 0.30,     # same photo bytes in another claim
    "early_policy_claim": 0.10,
}
EARLY_POLICY_DAYS = 30
IMPLAUSIBLE_FACTOR = 1.25

DEFAULT_THRESHOLDS = {"t_low": 0.25, "t_review": 0.50, "source": "default (not tuned)"}


def load_thresholds(path: str | Path | None = None, method: str = "rules") -> dict:
    """Thresholds tuned on the VALIDATION split by eval/train_fraud.py (expected-cost curve).

    Falls back to documented defaults when the file is absent."""
    path = Path(path or os.getenv("VERICLAIM_THRESHOLDS", Path(__file__).resolve().parents[1] / "models" / "thresholds.json"))
    if path.exists():
        try:
            th = json.loads(path.read_text(encoding="utf-8"))
            th = th.get(method, th if "t_review" in th else {})
            return {**DEFAULT_THRESHOLDS, **th}
        except (json.JSONDecodeError, OSError):
            pass
    return dict(DEFAULT_THRESHOLDS)


def _d(s):
    return date.fromisoformat(s) if s else None


def extract_features(store: EvidenceStore) -> dict[str, float]:
    """Numeric features computed from the EvidenceStore only (used by the GBM model)."""
    f: dict[str, float] = {}
    inc = store.first("incident_date")
    est_d = store.first("estimate_date")
    est_a = store.first("estimate_amount")
    dec_a = store.first("declared_amount")
    decl = store.first("declared_at")
    win = store.first("policy_window")
    ded = store.first("policy_deductible")
    imgs = store.by_kind("image_damage")
    inc_d = _d(inc.attributes["incident_date"]) if inc else None
    f["has_estimate"] = float(est_a is not None)
    f["has_images"] = float(bool(imgs))
    f["n_images"] = float(len(imgs))
    f["n_unusable_attachments"] = float(len(store.by_kind("image_quality")) + len(store.by_kind("document_quality")))
    f["declared_amount"] = float(dec_a.attributes["amount_eur"]) if dec_a else -1.0
    f["estimate_amount"] = float(est_a.attributes["amount_eur"]) if est_a else -1.0
    f["amount_ratio"] = (f["declared_amount"] / f["estimate_amount"]) if est_a and dec_a and f["estimate_amount"] > 0 else -1.0
    f["estimate_minus_incident_days"] = float((_d(est_d.attributes["estimate_date"]) - inc_d).days) if est_d and inc_d else -999.0
    f["declaration_delay_days"] = float((_d(decl.attributes["declared_at"]) - inc_d).days) if decl and inc_d else -999.0
    f["days_since_policy_start"] = float((inc_d - _d(win.attributes["effective_from"])).days) if win and inc_d else -999.0
    f["deductible"] = float(ded.attributes["deductible_eur"]) if ded else -1.0
    sev = [SEVERITY_ORDER.index(e.attributes.get("severity", "none")) for e in imgs]
    f["max_severity"] = float(max(sev)) if sev else -1.0
    f["damage_area_ratio"] = float(max((e.attributes.get("damage_area_ratio", 0.0) for e in imgs), default=-1.0))
    f["min_image_confidence"] = float(min((e.confidence for e in imgs), default=-1.0))
    if sev:
        hi = COST_BANDS_EUR[SEVERITY_ORDER[max(sev)]][1]
        f["amount_over_band"] = max(f["declared_amount"], f["estimate_amount"]) / hi
    else:
        f["amount_over_band"] = -1.0
    codes = {i["code"]: i["severity"] for i in store.consistency.issue_details}
    for c in ("zone_mismatch", "no_visible_damage", "description_zone_mismatch", "declared_before_incident",
              "type_description_disagree", "intake_issue"):
        f[f"issue_{c}"] = float(c in codes)
    pe = store.first("incident_type")
    f["peril_collision"] = float(bool(pe and pe.attributes.get("peril") == "collision"))
    f["peril_confidence"] = float(pe.confidence) if pe else 0.0
    return f


def aggregate(store: EvidenceStore) -> FraudBlock:
    """Rule baseline. Reads only the store (+ consistency block already written to it)."""
    sig: list[dict] = []

    def fire(code: str, ids: list[str], text: str, **extra):
        sig.append({"code": code, "weight": SIGNAL_WEIGHTS[code], "evidence_ids": ids, "explanation": text, **extra})

    details = {i["code"]: i for i in store.consistency.issue_details}
    if "estimate_predates_incident" in details:
        i = details["estimate_predates_incident"]
        fire("estimate_predates_incident", i["evidence_ids"], i["message"])
    if "declared_before_incident" in details:
        i = details["declared_before_incident"]
        fire("declared_before_incident", i["evidence_ids"], i["message"])
    if "amount_mismatch" in details:
        i = details["amount_mismatch"]
        r = i.get("ratio", 1.0)
        if r >= 2.0:
            fire("amount_inflation_strong", i["evidence_ids"], i["message"], ratio=r)
        elif r >= 1.3:
            fire("amount_inflation_moderate", i["evidence_ids"], i["message"], ratio=r)
    if "no_visible_damage" in details and store.first("estimate_amount"):
        i = details["no_visible_damage"]
        fire("no_visible_damage", i["evidence_ids"], "Devis presente mais aucune photo ne montre de dommage.")
    if "zone_mismatch" in details:
        i = details["zone_mismatch"]
        fire("zone_mismatch", i["evidence_ids"], i["message"])
    if "late_declaration" in details:
        i = details["late_declaration"]
        fire("late_declaration", i["evidence_ids"], i["message"])

    for e in store.by_kind("duplicate_attachment"):
        code = "document_reused_across_claims" if e.attributes.get("attachment_kind") == "pdf" else "photo_reused_across_claims"
        if not any(s["code"] == code for s in sig):
            fire(code, [e.evidence_id], e.claim, previously_seen_in=e.attributes.get("previously_seen_in"))

    imgs = store.by_kind("image_damage")
    amounts = [e for e in (store.first("declared_amount"), store.first("estimate_amount")) if e]
    if imgs and amounts:
        top = max(imgs, key=lambda e: SEVERITY_ORDER.index(e.attributes.get("severity", "none")))
        sev = top.attributes.get("severity", "none")
        hi = COST_BANDS_EUR[sev][1]
        biggest = max(amounts, key=lambda e: e.attributes["amount_eur"])
        if sev != "none" and biggest.attributes["amount_eur"] > IMPLAUSIBLE_FACTOR * hi:
            fire("amount_implausible_for_damage", [biggest.evidence_id, top.evidence_id],
                 f"Montant de {biggest.attributes['amount_eur']:g} EUR implausible pour un dommage {sev} observe "
                 f"(bande synthetique <= {hi:g} EUR).", band_max=hi)

    inc, win = store.first("incident_date"), store.first("policy_window")
    if inc and win:
        days = (_d(inc.attributes["incident_date"]) - _d(win.attributes["effective_from"])).days
        if 0 <= days < EARLY_POLICY_DAYS:
            fire("early_policy_claim", [inc.evidence_id, win.evidence_id],
                 f"Sinistre survenu {days} jours apres la prise d'effet de la police.", days=days)

    p = 1.0 - PRIOR
    for s in sig:
        p *= 1.0 - s["weight"]
    score = round(1.0 - p, 4)
    evaluable = store.first("estimate_amount") is not None
    signals = [f"{s['code']} (+{s['weight']:.2f}) : {s['explanation']}" for s in sig]
    if not evaluable:
        signals.append("evaluation_incomplete : devis absent ou illisible, les controles de montant ne sont pas "
                       "executables ; le score n'est pas interpretable comme un risque faible.")
    if not sig and evaluable:
        signals = []
    return FraudBlock(score=score, signals=signals, signal_details=sig, method="rules-noisy-or", evaluable=evaluable)


def risk_level(score: float, evaluable: bool, thresholds: dict) -> str:
    if not evaluable:
        return "unknown"
    if score >= thresholds["t_review"]:
        return "high"
    if score >= thresholds["t_low"]:
        return "medium"
    return "low"
