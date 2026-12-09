"""Audit fingerprint of a decision: proves afterwards that a decision was taken on exactly this set of evidence.

    fingerprint = sha256( canonical JSON of the EvidenceStore in the upstream contract format )
    canonical   = json.dumps(contract, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

The fingerprint is stored in the decision file (``results/runs/<claim_id>/decision_record.json``), NOT inside the
EvidenceStore: the store keeps exactly the fields of ``contracts/evidence-store.schema.json``.

    python -m vericlaim.audit            # writes decision_record.json for the archived runs (4 cases + demo)
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .models import EvidenceStore

CANONICALIZATION = 'json.dumps(contract, sort_keys=True, ensure_ascii=False, separators=(",", ":")), UTF-8'
ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "results" / "runs"


def canonical_bytes(contract: dict[str, Any]) -> bytes:
    return json.dumps(contract, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def fingerprint_contract(contract: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_bytes(contract)).hexdigest()


def fingerprint(store: EvidenceStore) -> str:
    return fingerprint_contract(store.to_contract())


def decision_record(run) -> dict[str, Any]:
    """Decision file content: the decision plus the fingerprint of the evidence it was taken on."""
    return {
        "claim_id": run.claim_id,
        "decision": run.decision.model_dump(mode="json"),
        "evidence_store_sha256": fingerprint(run.store),
        "evidence_count": len(run.store.evidences),
        "canonicalization": CANONICALIZATION,
        "purpose": "prouver après coup que la décision a été prise sur cet ensemble de preuves exactement",
        "disclaimer": run.decision.disclaimer,
    }


def write_record(run, out_dir: Path | str = RUNS) -> Path:
    out = Path(out_dir) / run.claim_id
    out.mkdir(parents=True, exist_ok=True)
    path = out / "decision_record.json"
    path.write_text(json.dumps(decision_record(run), indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def verify_archive(archive_dir: Path | str) -> dict[str, Any]:
    """Check an archived run folder: the stored evidence_store.json hashes to the recorded fingerprint."""
    d = Path(archive_dir)
    rec = json.loads((d / "decision_record.json").read_text(encoding="utf-8"))
    store = json.loads((d / "evidence_store.json").read_text(encoding="utf-8"))
    return {"recorded": rec["evidence_store_sha256"], "archived_store": fingerprint_contract(store),
            "match": rec["evidence_store_sha256"] == fingerprint_contract(store)}


def main() -> None:
    from .intake import load_dataset, load_sample_claim
    from .orchestrator import Orchestrator
    ds = ROOT / "data" / "synthetic-dataset"
    orch = Orchestrator(parallel=False)
    claims = load_dataset(ds) + [load_sample_claim(ROOT / "data" / "sample-claim", ds / "policies.json")]
    for c in claims:
        run = orch.run(c)
        path = write_record(run)  # only decision_record.json is written; the archived run files are not touched
        check = verify_archive(path.parent)
        print(f"{run.claim_id:14s} {run.decision.decision}/{run.decision.route}  sha256={check['recorded'][:16]}…  "
              f"archive concordante : {check['match']}")


if __name__ == "__main__":
    main()
