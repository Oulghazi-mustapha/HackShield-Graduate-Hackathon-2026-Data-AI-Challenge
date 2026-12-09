"""Shared helpers for the evaluation bench: load generated sets, run the pipeline, costs."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vericlaim import arbiter as arbiter_mod  # noqa: E402
from vericlaim.fraud import extract_features  # noqa: E402
from vericlaim.intake import load_sample_claim  # noqa: E402

GEN = ROOT / "data" / "generated"
RESULTS = ROOT / "results"
FIG = RESULTS / "figures"

# Expected-cost assumptions (EUR per claim), documented in the report. They only RANK
# operating points; they are not actuarial figures.
C_FN_AUTO = 2000.0      # fraudulent claim paid automatically (average overpayment)
C_HUMAN = 60.0          # generalist human review (~45 min)
C_FRAUD_REVIEW = 150.0  # fraud investigator review (~2 h)
C_FRICTION = 100.0      # honest customer sent to a fraud investigation (delay, dissatisfaction)
P_CATCH_HUMAN = 0.5     # share of frauds a generalist reviewer catches
# Generated sets contain ~35-45 % fraud BY DESIGN (enough positives to measure). A real portfolio
# has far fewer; thresholds are therefore tuned with importance weights that bring the fraud
# prevalence back to TARGET_PREVALENCE (assumption), under an operational capacity constraint.
TARGET_PREVALENCE = 0.10
MAX_FRAUD_REVIEW_RATE = 0.25


def prevalence_weights(labels, target: float = TARGET_PREVALENCE):
    labels = list(labels)
    pi = sum(labels) / len(labels)
    return [target / pi if y == 1 else (1 - target) / (1 - pi) for y in labels]


def route_cost(label: int, route: str) -> float:
    if label == 1:
        return {"automatic": C_FN_AUTO, "human_review": C_HUMAN + (1 - P_CATCH_HUMAN) * C_FN_AUTO,
                "fraud_review": C_FRAUD_REVIEW}[route]
    return {"automatic": 0.0, "human_review": C_HUMAN, "fraud_review": C_FRAUD_REVIEW + C_FRICTION}[route]


def load_labels(set_name: str) -> list[dict]:
    d = GEN / set_name
    labs = [json.loads(line) for line in (d / "labels.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    splits = {}
    if (d / "splits.json").exists():
        splits = json.loads((d / "splits.json").read_text(encoding="utf-8"))
    for lab in labs:
        lab["split"] = splits.get(lab["claim_id"], set_name)
        lab["dir"] = str(d / lab["claim_id"])
        lab["policies"] = str(d / "policies.json")
    return labs


def run_labelled(orch, labs: list[dict], keep_store: bool = True) -> list[dict]:
    recs = []
    for lab in labs:
        claim = load_sample_claim(Path(lab["dir"]), Path(lab["policies"]))
        r = orch.run(claim)
        steps = [s["step"] for s in r.decision.reasoning_steps]
        reached = "fraud_review" in steps
        rec = {"lab": lab, "run": r, "reached_fraud_step": reached,
               "material": any(i["severity"] == "material" for i in r.store.consistency.issue_details),
               "features": extract_features(r.store) if reached else None}
        if not keep_store:
            rec["run"] = None
            rec["summary"] = r.to_dict()
        recs.append(rec)
    return recs


def reroute(rec: dict, thresholds: dict, score: float | None = None) -> str:
    """Re-run the (blind, cheap) arbiter on the stored EvidenceStore with other thresholds/score."""
    store = rec["run"].store
    if score is None:
        return arbiter_mod.decide(store, thresholds).route
    old = store.fraud.score
    store.fraud.score = float(score)
    try:
        return arbiter_mod.decide(store, thresholds).route
    finally:
        store.fraud.score = old
