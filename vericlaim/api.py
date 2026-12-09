"""Optional HTTP API (FastAPI). Not required by tests, demo or evaluation.

    pip install fastapi uvicorn
    uvicorn vericlaim.api:app --port 8000      # then open http://127.0.0.1:8000/docs

Endpoints
  GET  /health                 liveness + active thresholds
  GET  /cases                  ids of the 4 provided synthetic cases
  POST /cases/{claim_id}       run one provided case
  POST /claims                 run a claim posted in the claims.json format; attachment paths are resolved
                               against data/synthetic-dataset and must stay inside the repository data/ folder
Same deterministic pipeline as the CLI; the response carries the decision, the EvidenceStore (upstream
contract) and a compact trace. Synthetic prototype: no real insurance decision.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException

from .intake import load_dataset, load_policies
from .orchestrator import ROOT, Orchestrator

DATASET = ROOT / "data" / "synthetic-dataset"
DATA_ROOT = (ROOT / "data").resolve()

app = FastAPI(title="VeriClaim API", version="1.0",
              description="Prototype sur donnees synthetiques - aucune decision d'assurance reelle.")
_orch = Orchestrator(parallel=False)
_policies = load_policies(DATASET / "policies.json")


def _response(run) -> dict[str, Any]:
    return {"decision": run.decision.model_dump(mode="json"), "evidence_store": run.store.to_contract(),
            "error_states": run.error_states, "latency_ms": round(run.latency_ms, 2),
            "trace": [{"step": t.step, "status": t.status, "state": t.error_state.value if t.error_state else None,
                       "detail": t.detail} for t in run.trace]}


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "thresholds": {k: _orch.thresholds[k] for k in ("t_low", "t_review")},
            "fraud_backend": _orch.fraud_backend}


@app.get("/cases")
def cases() -> list[str]:
    return [c["claim_id"] for c in json.loads((DATASET / "claims.json").read_text(encoding="utf-8"))]


@app.post("/cases/{claim_id}")
def run_case(claim_id: str) -> dict:
    claim = next((c for c in load_dataset(DATASET) if c.claim_id == claim_id), None)
    if claim is None:
        raise HTTPException(status_code=404, detail=f"unknown case {claim_id}")
    return _response(_orch.run(claim))


@app.post("/claims")
def run_claim(payload: dict[str, Any]) -> dict:
    for att in payload.get("attachments") or []:
        rel = att if isinstance(att, str) else (att.get("path") if isinstance(att, dict) else None)
        if not isinstance(rel, str):
            continue
        resolved = (DATASET / rel).resolve()
        if DATA_ROOT not in resolved.parents:
            raise HTTPException(status_code=400, detail=f"attachment path outside the data folder: {rel}")
    # invalid payloads are not HTTP errors: the pipeline returns an invalid_input state and a human-review decision
    return _response(_orch.run(payload, base_dir=DATASET, policies=_policies))
