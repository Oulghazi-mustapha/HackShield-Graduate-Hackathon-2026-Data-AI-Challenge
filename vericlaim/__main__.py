"""CLI:  python -m vericlaim dataset | sample | claim <dir> [--out results/runs]"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .intake import load_dataset, load_sample_claim
from .orchestrator import ROOT, Orchestrator


def main() -> None:
    ap = argparse.ArgumentParser(prog="vericlaim")
    ap.add_argument("what", choices=["dataset", "sample", "claim"])
    ap.add_argument("path", nargs="?", help="claim directory containing claim.json (for 'claim')")
    ap.add_argument("--out", default=str(ROOT / "results" / "runs"))
    a = ap.parse_args()
    policies = ROOT / "data" / "synthetic-dataset" / "policies.json"
    if a.what == "dataset":
        claims = load_dataset(ROOT / "data" / "synthetic-dataset")
    elif a.what == "sample":
        claims = [load_sample_claim(ROOT / "data" / "sample-claim", policies)]
    else:
        claims = [load_sample_claim(Path(a.path), policies)]
    orch = Orchestrator()
    for c in claims:
        r = orch.run(c)
        out = r.save(a.out)
        d = r.decision
        print(f"{d.claim_id:14s} {d.decision:13s} {d.route:13s} fraud={d.fraud_risk:7s} "
              f"score={d.fraud_score} eligible={d.eligible_amount_eur} conf={d.confidence} "
              f"states={r.error_states} -> {out}")
        print("   citations:", json.dumps(d.citations))


if __name__ == "__main__":
    main()
