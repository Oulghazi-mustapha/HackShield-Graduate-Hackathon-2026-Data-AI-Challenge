"""Naive policy baseline: decide everything automatically, no review at all.

Compared with our routing on the SAME bench records (results/records/{test,control}.jsonl, no re-run)
and with the cost assumptions already documented in eval/common.py (C_FN_AUTO, C_HUMAN, C_FRAUD_REVIEW,
C_FRICTION, P_CATCH_HUMAN, TARGET_PREVALENCE).

  costly errors of the naive policy:
    * every fraudulent claim is paid automatically (cost C_FN_AUTO each);
    * every incomplete claim (missing estimate / photos, unusable photos) is settled without sufficient
      evidence; the cost model has no price for this, so it is reported as a count only.
Output: results/baseline_naive.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from eval import common as C  # noqa: E402


def load(name):
    return [json.loads(x) for x in (ROOT / "results" / "records" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]


def policy_stats(recs, route_of):
    lab = [r for r in recs if r.get("fraud_label") in (0, 1)]
    inc = [r for r in recs if r.get("fraud_label") is None]
    ys = [r["fraud_label"] for r in lab]
    w = C.prevalence_weights(ys, C.TARGET_PREVALENCE)
    costs = [C.route_cost(r["fraud_label"], route_of(r)) for r in lab]
    return {
        "frauds_paid_automatically": sum(1 for r in lab if r["fraud_label"] == 1 and route_of(r) == "automatic"),
        "frauds_total": sum(ys),
        "honest_sent_to_review": sum(1 for r in lab if r["fraud_label"] == 0 and route_of(r) != "automatic"),
        "honest_total": len(ys) - sum(ys),
        "incomplete_settled_without_evidence": sum(1 for r in inc if route_of(r) == "automatic"),
        "incomplete_total": len(inc),
        "review_rate": round(sum(1 for r in recs if route_of(r) != "automatic") / len(recs), 4),
        "expected_cost_per_claim_eur": round(sum(costs) / len(costs), 2),
        "expected_cost_per_claim_eur_at_target_prevalence": round(sum(wi * c for wi, c in zip(w, costs)) / sum(w), 2),
    }


def main():
    out = {"cost_assumptions_eur": {"fraud_paid_automatically": C.C_FN_AUTO, "human_review": C.C_HUMAN,
                                    "fraud_review": C.C_FRAUD_REVIEW, "honest_customer_friction": C.C_FRICTION,
                                    "human_catch_rate": C.P_CATCH_HUMAN},
           "target_prevalence": C.TARGET_PREVALENCE,
           "population": "claims with a defined fraud label for costs; incomplete claims counted separately",
           "source": "results/records/{test,control}.jsonl"}
    for split in ("test", "control"):
        recs = load(split)
        out[split] = {"n": len(recs), "naive_all_automatic": policy_stats(recs, lambda r: "automatic"),
                      "veriClaim_routing": policy_stats(recs, lambda r: r["route"])}
    (ROOT / "results" / "baseline_naive.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = main()
    for s in ("test", "control"):
        print(s, json.dumps(o[s], indent=1))
