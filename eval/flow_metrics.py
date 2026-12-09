"""Automation rate on a CLEAN flow, computed from the existing bench records (no re-run).

The bench is deliberately adversarial (fraud scenarios, missing pieces, unusable photos). This
script answers: on honest and complete claims only, which share is decided automatically?

  clean flow = generated claims whose fraud label is 0 (honest) and whose scenario has no missing
               or unusable piece (those have an undefined fraud label); perturbations excluded
               (they live in results/records/perturbations.jsonl and are not read here).
  strict     = 'clean_covered' scenario only (covered collision, complete, consistent).

Inputs : results/records/test.jsonl, results/records/control.jsonl, results/metrics.json
Output : results/flow_metrics.json
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REC = ROOT / "results" / "records"


def load(name: str) -> list[dict]:
    return [json.loads(x) for x in (REC / f"{name}.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]


def summarise(recs: list[dict]) -> dict:
    n = len(recs)
    auto = sum(r["route"] == "automatic" for r in recs)
    by = defaultdict(lambda: [0, 0])
    for r in recs:
        by[r["scenario"]][0] += r["route"] == "automatic"
        by[r["scenario"]][1] += 1
    return {"n": n, "n_automatic": auto, "automatic_rate": round(auto / n, 4) if n else None,
            "by_scenario": {k: {"automatic": a, "n": b} for k, (a, b) in sorted(by.items())}}


def main() -> dict:
    metrics = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))
    out = {"definition": __doc__.strip().split("\n\n")[1].strip(), "source": "results/records/{test,control}.jsonl"}
    for split in ("test", "control"):
        recs = load(split)
        clean = [r for r in recs if r.get("fraud_label") == 0]
        strict = [r for r in recs if r.get("scenario") == "clean_covered"]
        out[split] = {"clean_flow": summarise(clean), "strict_clean_covered": summarise(strict),
                      "all_claims_review_rate": metrics[split]["decision"]["human_or_fraud_review_rate"],
                      "share_of_bench_that_is_clean": round(len(clean) / len(recs), 4)}
    (ROOT / "results" / "flow_metrics.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = main()
    for s in ("test", "control"):
        c, k = o[s]["clean_flow"], o[s]["strict_clean_covered"]
        print(f"{s}: flux propre {c['n_automatic']}/{c['n']} = {c['automatic_rate']} automatiques ; strict {k['n_automatic']}/{k['n']} = "
              f"{k['automatic_rate']} ; revue sur tout le banc {o[s]['all_claims_review_rate']} ; part propre du banc {o[s]['share_of_bench_that_is_clean']}")
        print("   ", {sc: f"{v['automatic']}/{v['n']}" for sc, v in c["by_scenario"].items()})
