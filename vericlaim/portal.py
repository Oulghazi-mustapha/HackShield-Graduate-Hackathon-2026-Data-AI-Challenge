"""Static review portal: one self-contained HTML file (no CDN, no font download, works offline).

    python -m vericlaim.portal            ->  results/portal/index.html

Views: command centre (queue + routing), claim file (decision with CLICKABLE citations, evidence
graph, fraud-score waterfall/gauge, counterfactuals, clauses, trace, letter), damage view (parts list,
2D SVG car schematic side + top, detail card with severity / confidence / cited evidences) and
evaluation (figures read from results/metrics.json).

Everything shown is derived from the EvidenceStore, the decision and the trace (same boundary as the
arbiter); nothing simulates a feature the prototype does not have.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from . import fraud as fraud_mod
from .citations import validate_citations
from .intake import load_dataset, load_sample_claim
from .orchestrator import ROOT, Orchestrator, RunResult
from .zones import ZONE_LABELS_FR

_ACCENTS = {"portiere": "portière", "arriere": "arrière", "flanc droit": "flanc droit"}


def pretty_label(code: str) -> str:
    label = ZONE_LABELS_FR.get(code, code)
    for a, b in _ACCENTS.items():
        label = label.replace(a, b)
    return label[:1].upper() + label[1:]

OUT = ROOT / "results" / "portal" / "index.html"

# Parts drawn on the 2D schematic (canonical zone vocabulary of vericlaim.zones) and which photo view shows them.
PARTS = [
    ("front_bumper", "Avant", "front"), ("front_hood", "Avant", "front"),
    ("left_front_wing", "Flanc gauche", "side-left"), ("left_front_door", "Flanc gauche", "side-left"),
    ("left_rear_door", "Flanc gauche", "side-left"), ("left_rear_wing", "Flanc gauche", "side-left"),
    ("right_front_wing", "Flanc droit", "side-right"), ("right_front_door", "Flanc droit", "side-right"),
    ("right_rear_door", "Flanc droit", "side-right"), ("right_rear_wing", "Flanc droit", "side-right"),
    ("rear_tailgate", "Arrière", "rear"), ("rear_bumper", "Arrière", "rear"),
]


def waterfall(run: RunResult) -> list[dict]:
    """Sequential noisy-OR decomposition: each signal's increment in score space."""
    steps = [{"label": "prior (risque residuel)", "start": 0.0, "end": fraud_mod.PRIOR, "ids": [], "kind": "prior"}]
    cur = fraud_mod.PRIOR
    for s in sorted(run.store.fraud.signal_details, key=lambda x: -x["weight"]):
        new = 1 - (1 - cur) * (1 - s["weight"])
        steps.append({"label": s["code"], "start": round(cur, 4), "end": round(new, 4), "ids": s["evidence_ids"],
                      "kind": "signal", "weight": s["weight"], "explanation": s["explanation"]})
        cur = new
    return steps


def _view_key(ev) -> str | None:
    v = ev.attributes.get("view")
    if v == "side":
        return f"side-{ev.attributes.get('side') or 'left'}"
    return v if v in ("front", "rear") else None


# View-level "no damage" affirmations of the image agent use a coarse zone; they cover every part of that view.
COARSE_ZONES = {
    "left_side": {"left_front_wing", "left_front_door", "left_rear_door", "left_rear_wing"},
    "right_side": {"right_front_wing", "right_front_door", "right_rear_door", "right_rear_wing"},
    "rear": {"rear_bumper", "rear_tailgate"},
    "front": {"front_bumper", "front_hood"},
}


SEV_FR = {"none": "aucun", "minor": "léger", "moderate": "modéré", "severe": "important"}  # display only, agreed with "Dommage"


def _affirms(ev, code: str) -> bool:
    z = ev.attributes.get("zone")
    return z == code or code in COARSE_ZONES.get(z, ())


def damage_parts(store) -> list[dict]:
    """State of each vehicle part, derived ONLY from what the evidences AFFIRM.

    Same rule as ``unknown != low``: the absence of a detection is never evidence of integrity.

    endommage    : the image agent affirms damage on this exact part
    contradiction: cited by the estimate while the auditor raised a material zone contradiction
                   (zone_mismatch, or no_visible_damage when a photo affirms this part is undamaged)
    devis_seul   : cited by the estimate, no photo affirmation about this part
    intact       : the image agent explicitly AFFIRMS no damage on this part or on its whole view
                   ("La vue ... ne montre pas de dommage notable")
    non_observe  : nothing affirmed about this part (even if a photo of the same side shows damage elsewhere)
    """
    imgs = store.by_kind("image_damage")
    est = store.first("estimate_zone")
    est_zones = set(est.attributes.get("zones") or []) if est else set()
    material = {i["code"]: i for i in store.consistency.issue_details if i["severity"] == "material"}
    unusable = [e.evidence_id for e in store.by_kind("image_quality")]
    extra_codes = [z for z in sorted(est_zones) if z not in {p[0] for p in PARTS}]
    out = []
    for code, group, view in PARTS + [(z, "Autre", None) for z in extra_codes]:
        dmg = [e for e in imgs if e.attributes.get("zone") == code and e.attributes.get("severity") not in (None, "none")]
        clear = [e for e in imgs if e.attributes.get("severity") == "none" and _affirms(e, code)]
        same_view = [e for e in imgs if view and _view_key(e) == view]
        row = {"code": code, "label": pretty_label(code), "group": group, "view": view,
               "severity": None, "confidence": None, "evidence_ids": [], "note": ""}
        if dmg:
            top = max(dmg, key=lambda e: e.confidence)
            row.update(state="endommage", severity=top.attributes["severity"], confidence=top.confidence,
                       evidence_ids=[e.evidence_id for e in dmg])
            if code in est_zones:
                row["evidence_ids"].append(est.evidence_id)
                row["note"] = (f"Dommage {SEV_FR.get(top.attributes['severity'], top.attributes['severity'])} affirmé par l'agent image sur la photo "
                               f"{top.source_ref.split('#')[0]}, à l'endroit indiqué par le devis : les deux sources concordent.")
            elif est is not None:
                row["note"] = (f"Dommage {SEV_FR.get(top.attributes['severity'], top.attributes['severity'])} affirmé sur la photo {top.source_ref.split('#')[0]} ; "
                               "cette pièce ne figure pas au devis.")
            else:
                row["note"] = (f"Dommage {SEV_FR.get(top.attributes['severity'], top.attributes['severity'])} affirmé sur la photo {top.source_ref.split('#')[0]} ; "
                               "aucun devis lisible.")
        elif code in est_zones and ("zone_mismatch" in material or (clear and "no_visible_damage" in material)):
            issue = material.get("zone_mismatch") or material["no_visible_damage"]
            row.update(state="contradiction", confidence=est.confidence,
                       evidence_ids=[est.evidence_id] + [e for e in issue["evidence_ids"] if e != est.evidence_id])
            row["note"] = ("Citée au devis, mais les photos affirment un dommage sur une autre zone : contradiction matérielle (C-04)."
                           if "zone_mismatch" in material else
                           "Citée au devis, alors que l'agent image affirme que la vue ne montre pas de dommage : "
                           "contradiction matérielle (C-04).")
        elif code in est_zones:
            row.update(state="devis_seul", confidence=est.confidence, evidence_ids=[est.evidence_id])
            row["note"] = ("Citée au devis ; l'agent image n'affirme rien sur cette pièce (la photo de cette vue montre un "
                           "dommage localisé ailleurs, ce qui ne prouve ni dommage ni intégrité ici)." if same_view else
                           "Citée au devis ; aucune photo exploitable de cette zone.")
        elif clear:
            top = max(clear, key=lambda e: e.confidence)
            row.update(state="intact", severity="none", confidence=top.confidence, evidence_ids=[e.evidence_id for e in clear])
            row["note"] = "L'agent image affirme explicitement l'absence de dommage notable sur cette vue : intégrité étayée par une preuve."
        else:
            row.update(state="non_observe")
            if same_view:
                row["note"] = ("Non observée : la photo de cette vue montre un dommage sur une autre pièce, et l'agent image "
                               "n'affirme rien sur celle-ci. L'absence de détection ne prouve pas l'intégrité.")
            else:
                row["note"] = ("Aucune photo exploitable de cette zone" + (" (photos inexploitables : " + ", ".join(unusable) + ")."
                                                                           if unusable else "."))
        out.append(row)
    return out


def photos_payload(claim, store) -> list[dict]:
    """Original photos of the claim for the side-by-side view (display only, never read by the pipeline).

    SVGs are shown through an <img> data URI, so no script inside a file can run."""
    import base64
    out = []
    for att in getattr(claim, "attachments", []) or []:
        if att.kind != "image":
            continue
        path = Path(att.path)
        ev = next((e for e in store.evidences if e.attributes.get("kind") in ("image_damage", "image_quality")
                   and e.source_ref.split("#")[0] == path.name), None)
        row = {"file": path.name, "evidence_id": ev.evidence_id if ev else None, "svg_b64": None, "reason": None}
        if not path.exists():
            row["reason"] = "fichier absent"
        elif path.suffix.lower() != ".svg":
            row["reason"] = "format raster non embarqué"
        elif path.stat().st_size == 0 or path.stat().st_size > 300_000:
            row["reason"] = "fichier vide" if path.stat().st_size == 0 else "fichier trop volumineux"
        else:
            row["svg_b64"] = base64.b64encode(path.read_bytes()).decode("ascii")
        out.append(row)
    return out


def run_payload(run: RunResult, expected: dict | None = None, group: str = "", clause_index: dict | None = None,
                claim=None) -> dict:
    st = run.store
    E = st.first
    facts = {
        "incident_date": (E("incident_date").attributes["incident_date"] if E("incident_date") else None),
        "peril": (E("incident_type").attributes.get("peril") if E("incident_type") else None),
        "declared_eur": (E("declared_amount").attributes["amount_eur"] if E("declared_amount") else None),
        "estimate_eur": (E("estimate_amount").attributes["amount_eur"] if E("estimate_amount") else None),
        "estimate_date": (E("estimate_date").attributes["estimate_date"] if E("estimate_date") else None),
        "estimate_zone": (E("estimate_zone").attributes.get("text") if E("estimate_zone") else None),
        "estimate_ref": (E("estimate_reference").attributes.get("reference") if E("estimate_reference") else None),
        "deductible_eur": (E("policy_deductible").attributes["deductible_eur"] if E("policy_deductible") else None),
        "policy_id": (E("policy_coverage").attributes.get("policy_id") if E("policy_coverage") else None),
        "n_photos": len(st.by_kind("image_damage")) + len(st.by_kind("image_quality")),
    }
    valid = validate_citations(run.decision, st, clause_index).valid if clause_index is not None else None
    return {
        "claim_id": run.claim_id, "group": group,
        "decision": run.decision.model_dump(mode="json"),
        "expected": expected, "facts": facts, "citations_valid": valid,
        "evidences": [{"id": e.evidence_id, "source_type": e.source_type, "source_ref": e.source_ref, "claim": e.claim,
                       "confidence": e.confidence, "kind": e.attributes.get("kind"), "by": e.produced_by,
                       "attributes": {k: v for k, v in e.attributes.items() if k not in ("kind", "text")}}
                      for e in st.evidences],
        "fraud": {"score": st.fraud.score, "evaluable": st.fraud.evaluable, "method": st.fraud.method,
                  "waterfall": waterfall(run)},
        "consistency": {"status": st.consistency.status, "issues": st.consistency.issue_details},
        "parts": damage_parts(st),
        "trace": [{"step": t.step, "status": t.status, "detail": t.detail, "state": t.error_state.value if t.error_state else None,
                   "attempt": t.attempt, "ms": round(t.duration_ms, 2)} for t in run.trace],
        "letter": run.letter, "latency_ms": round(run.latency_ms, 2), "error_states": run.error_states,
        "counterfactual": run.counterfactual,
        "photos": photos_payload(claim, st) if claim is not None else [],
        "audit_sha256": _fingerprint(st),
        "export_pdf": (f"../exports/{run.claim_id}.pdf" if (ROOT / "results" / "exports" / f"{run.claim_id}.pdf").exists() else None),
    }


def _deposit_data(ds: Path) -> dict:
    """Material for the deposit screen: provided test cases, policy register, attachment files (no secret, all synthetic)."""
    from .intake import SUPPORTED_EXT
    files = [{"path": f"../sample-claim/{f.name}", "kind": SUPPORTED_EXT[f.suffix.lower()], "name": f.name}
             for f in sorted((ROOT / "data" / "sample-claim").iterdir())
             if f.suffix.lower() in SUPPORTED_EXT and f.name != "claim.json"]
    return {"cases": json.loads((ds / "claims.json").read_text(encoding="utf-8")),
            "policies": json.loads((ds / "policies.json").read_text(encoding="utf-8")), "files": files}


def _attachment_fingerprints(claim) -> list[dict]:
    """SHA-256 of each readable attachment (display only: the archived decisions are not recomputed)."""
    from .history import sha256_file
    out = []
    for att in getattr(claim, "attachments", []) or []:
        p = Path(att.path)
        if p.exists() and p.is_file():
            out.append({"file": p.name, "kind": att.kind, "sha256": sha256_file(p)})
    return out


def duplicate_register(ordered: list[tuple[str, list[dict]]]) -> dict[str, list[dict]]:
    """First-seen register over the provided claims, in deposit order (same rule as demo.py --moment duplicates)."""
    seen: dict[str, list[str]] = {}
    out: dict[str, list[dict]] = {}
    for claim_id, fps in ordered:
        out[claim_id] = [{**fp, "seen_in": list(seen[fp["sha256"]])} for fp in fps if seen.get(fp["sha256"])]
        for fp in fps:
            ids = seen.setdefault(fp["sha256"], [])
            if claim_id not in ids:
                ids.append(claim_id)
    return out


def _fingerprint(store) -> str:
    from .audit import fingerprint
    return fingerprint(store)


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _metrics_summary() -> dict | None:
    """Figures for the evaluation view, read from the bench output (never computed here)."""
    p = ROOT / "results" / "metrics.json"
    if not p.exists():
        return None
    m = json.loads(p.read_text(encoding="utf-8"))
    o = m["all_runs_ops"]
    return {
        "official4": m["official4"]["cases"], "official_all_match": m["official4"]["all_match"],
        "test": {k: m["test"]["decision"][k] for k in ("n", "joint_accuracy", "decisions_without_valid_citation_rate",
                                                         "human_or_fraud_review_rate", "review_recall_cases_needing_human")},
        "control": {k: m["control"]["decision"][k] for k in ("n", "joint_accuracy", "decisions_without_valid_citation_rate",
                                                               "human_or_fraud_review_rate", "review_recall_cases_needing_human")},
        "fraud_test": {k: m["test"]["fraud"][k] for k in ("precision", "recall", "f1")},
        "fraud_control": {k: m["control"]["fraud"][k] for k in ("precision", "recall", "f1")},
        "ops": {"latency_ms_mean": o["latency_ms_mean"], "latency_ms_p95": o["latency_ms_p95"],
                "citation_existing_rate": o["citation_existing_rate"], "schema_errors": o["evidence_store_schema_errors"],
                "api_cost": o["cost_eur_per_claim_default_offline"]["api_cost"], "n_runs": o["n"]},
        "perturbations": {"n_runs": m["perturbations"]["n_runs"], "pass_rate": m["perturbations"]["pass_rate"],
                          "table": m["perturbations"]["table"]},
        "counterfactual_auto": (m.get("counterfactual") or {}).get("test", {}).get("effective_support_rate_automatic"),
        "flow": _read_json(ROOT / "results" / "flow_metrics.json"),
        "source": "results/metrics.json (eval/run_eval.py)",
    }


def collect(include_generated: bool = True) -> tuple[list[dict], dict]:
    from .faults import HallucinatingArbiter
    orch = Orchestrator(parallel=False)
    ci = orch.clause_index
    ds = ROOT / "data" / "synthetic-dataset"
    expected = {r["claim_id"]: r for r in json.loads((ds / "expected-results.json").read_text(encoding="utf-8"))}
    runs = []
    register = []  # provided claims in deposit order, for the duplicate banner
    for c in load_dataset(ds):
        register.append((c.claim_id, _attachment_fingerprints(c)))
        e = expected[c.claim_id]
        rr = orch.run(c)
        orch.explain(rr)
        runs.append(run_payload(rr, {"decision": e["coverage_decision"], "route": e["route"],
                                     "fraud_risk": e["fraud_risk"], "citations": e["required_citations"]},
                                "Cas fournis", ci, claim=c))
    demo_claim = load_sample_claim(ROOT / "data" / "sample-claim", ds / "policies.json")
    register.append((demo_claim.claim_id, _attachment_fingerprints(demo_claim)))
    demo = orch.run(demo_claim)
    orch.explain(demo)
    runs.append(run_payload(demo, None, "Cas fournis", ci, claim=demo_claim))
    hal_claim = load_dataset(ds)[0]
    hal = Orchestrator(arbiter=HallucinatingArbiter(), parallel=False).run(hal_claim)
    p = run_payload(hal, None, "Panne injectée", ci, claim=hal_claim)
    p["claim_id"] = hal.claim_id + " (citation inventée rejetée)"
    p["decision"]["claim_id"] = p["claim_id"]
    runs.append(p)
    gen = ROOT / "data" / "generated" / "dev"
    if include_generated and (gen / "labels.jsonl").exists():
        splits = json.loads((gen / "splits.json").read_text(encoding="utf-8"))
        for line in (gen / "labels.jsonl").read_text(encoding="utf-8").splitlines():
            lab = json.loads(line)
            if splits.get(lab["claim_id"]) != "test":
                continue
            gclaim = load_sample_claim(gen / lab["claim_id"], gen / "policies.json")
            r = orch.run(gclaim)
            orch.explain(r)
            runs.append(run_payload(r, {"decision": lab["decision"], "route": lab["route"], "scenario": lab["scenario"],
                                        "fraud": lab["fraud"], "citations": lab["required_citations"]}, "Test généré", ci,
                                    claim=gclaim))
    dups = duplicate_register(register)
    for r in runs:
        if r["group"] == "Cas fournis":
            r["duplicates"] = dups.get(r["claim_id"], [])
    meta = {"thresholds": orch.thresholds, "n": len(runs), "metrics": _metrics_summary(), "deposit": _deposit_data(ds)}
    return runs, meta


def render(runs: list[dict], meta: dict) -> str:
    from .portal_assets import page
    data = json.dumps({"runs": runs, "meta": meta}, ensure_ascii=False).replace("</", "<\\/")
    return page(data)


def build(out: Path = OUT, include_generated: bool = True) -> Path:
    runs, meta = collect(include_generated)
    out.parent.mkdir(parents=True, exist_ok=True)
    html = render(runs, meta)
    import re
    bad = re.findall(r"\b(?:vers[ée]e?s?|pay[ée]e?s?|paiement effectu[ée])\b", html, flags=re.I)
    if bad:  # the system never pays anything: the right word is "éligible"
        raise SystemExit(f"payment wording found in the portal: {sorted(set(bad))}")
    out.write_text(html, encoding="utf-8")
    return out


if __name__ == "__main__":
    p = build(include_generated="--no-generated" not in sys.argv)
    print("written", p, f"({p.stat().st_size // 1024} KB)")
