"""Cross-modal consistency auditor. Reads ONLY the EvidenceStore.

Each issue is typed (code, severity material|minor, cited evidence ids) so that the
fraud aggregator and the arbiter can cite the exact evidences behind a contradiction.
"""
from __future__ import annotations

from datetime import date

from .models import ConsistencyBlock, EvidenceStore
from .zones import ZONE_LABELS_FR, coarse, zones_compatible

AMOUNT_RATIO_MATERIAL = 2.0
AMOUNT_RATIO_MINOR = 1.3
LATE_DECLARATION_DAYS = 30


def _d(s: str | None) -> date | None:
    return date.fromisoformat(s) if s else None


def usable_images(store: EvidenceStore):
    return [e for e in store.by_kind("image_damage")]


def audit(store: EvidenceStore) -> ConsistencyBlock:
    issues: list[dict] = []

    def add(code: str, severity: str, ids: list[str], msg: str, **extra):
        issues.append({"code": code, "severity": severity, "evidence_ids": ids, "message": msg, **extra})

    inc = store.first("incident_date")
    est_date = store.first("estimate_date")
    decl_at = store.first("declared_at")
    est_amt = store.first("estimate_amount")
    decl_amt = store.first("declared_amount")
    peril_ev = store.first("incident_type")
    peril = peril_ev.attributes.get("peril") if peril_ev else "unknown"
    images = usable_images(store)
    est_zone = store.first("estimate_zone")
    descr = store.first("description")

    inc_d = _d(inc.attributes.get("incident_date")) if inc else None
    if inc_d and est_date:
        ed = _d(est_date.attributes["estimate_date"])
        if ed < inc_d:
            add("estimate_predates_incident", "material", [est_date.evidence_id, inc.evidence_id],
                f"Le devis ({ed}) est anterieur au sinistre declare ({inc_d}).", days=(inc_d - ed).days)
    if inc_d and decl_at:
        dd = _d(decl_at.attributes["declared_at"])
        if dd < inc_d:
            add("declared_before_incident", "material", [decl_at.evidence_id, inc.evidence_id],
                f"La declaration ({dd}) precede la date du sinistre ({inc_d}).")
        elif (dd - inc_d).days > LATE_DECLARATION_DAYS:
            add("late_declaration", "minor", [decl_at.evidence_id, inc.evidence_id],
                f"Declaration tardive : {(dd - inc_d).days} jours apres le sinistre.", days=(dd - inc_d).days)
    if est_amt and decl_amt and est_amt.attributes["amount_eur"] > 0:
        r = decl_amt.attributes["amount_eur"] / est_amt.attributes["amount_eur"]
        if r >= AMOUNT_RATIO_MATERIAL or r <= 1 / AMOUNT_RATIO_MATERIAL:
            add("amount_mismatch", "material", [decl_amt.evidence_id, est_amt.evidence_id],
                f"Le montant declare ({decl_amt.attributes['amount_eur']:g} EUR) vaut {r:.2f} fois le devis "
                f"({est_amt.attributes['amount_eur']:g} EUR).", ratio=round(r, 3))
        elif r >= AMOUNT_RATIO_MINOR or r <= 1 / AMOUNT_RATIO_MINOR:
            add("amount_mismatch", "minor", [decl_amt.evidence_id, est_amt.evidence_id],
                f"Ecart entre montant declare et devis (ratio {r:.2f}).", ratio=round(r, 3))

    damaged = [e for e in images if e.attributes.get("severity") not in (None, "none")]
    if peril == "collision" and images and not damaged:
        add("no_visible_damage", "material", [e.evidence_id for e in images] + ([est_amt.evidence_id] if est_amt else []),
            "Aucune photo exploitable ne montre de dommage alors qu'une collision est declaree.")
    if est_zone and damaged:
        est_codes = est_zone.attributes.get("zones") or []
        img_codes = [e.attributes["zone"] for e in damaged if e.attributes.get("zone")]
        if est_codes and img_codes and not zones_compatible(est_codes, img_codes):
            add("zone_mismatch", "material", [est_zone.evidence_id] + [e.evidence_id for e in damaged],
                "La zone du devis (" + ", ".join(ZONE_LABELS_FR.get(z, z) for z in est_codes) +
                ") ne correspond pas a la zone endommagee observee (" +
                ", ".join(ZONE_LABELS_FR.get(z, z) for z in img_codes) + ").")
    if descr and damaged:
        dz = set(descr.attributes.get("zones") or [])
        iz = set().union(*(coarse(e.attributes["zone"]) for e in damaged if e.attributes.get("zone")))
        directional = dz & {"front", "rear", "left", "right"}
        if directional and iz and not (directional & iz):
            add("description_zone_mismatch", "minor", [descr.evidence_id] + [e.evidence_id for e in damaged],
                f"La description evoque {sorted(directional)} mais le dommage observe est {sorted(iz)}.")
    if peril == "mechanical_failure" and est_zone:
        codes = est_zone.attributes.get("zones") or []
        if codes and "engine" not in codes:
            add("estimate_unrelated_to_peril", "minor", [est_zone.evidence_id, peril_ev.evidence_id],
                "Le devis porte sur la carrosserie alors que le sinistre declare est une panne mecanique.")
    if peril_ev and not peril_ev.attributes.get("description_agrees", True):
        add("type_description_disagree", "minor", [peril_ev.evidence_id],
            f"Le type declare ({peril}) differe du type suggere par la description "
            f"({peril_ev.attributes.get('description_peril')}).")
    for e in store.by_kind("duplicate_attachment"):
        add("duplicate_attachment", "material", [e.evidence_id], e.claim,
            previously_seen_in=e.attributes.get("previously_seen_in"), attachment_kind=e.attributes.get("attachment_kind"))
    for e in store.by_kind("estimate_amount_conflict"):
        add("estimate_amount_conflict", "material", [e.evidence_id], e.claim)
    for e in store.by_kind("intake_issue"):
        add("intake_issue", "minor", [e.evidence_id], e.attributes["issue"])
    for e in store.by_kind("image_quality") + store.by_kind("document_quality"):
        add("unusable_attachment", "minor", [e.evidence_id], e.claim)

    status = ("inconsistent" if any(i["severity"] == "material" for i in issues)
              else "ambiguous" if issues else "consistent")
    return ConsistencyBlock(status=status, issues=[i["message"] for i in issues], issue_details=issues)
