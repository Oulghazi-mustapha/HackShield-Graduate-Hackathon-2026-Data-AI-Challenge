"""Audit fingerprint: replaying an archived claim gives the same decision and the same fingerprint."""
import json

import jsonschema

from conftest import DATASET, ROOT, SAMPLE
from vericlaim.audit import fingerprint, fingerprint_contract, verify_archive
from vericlaim.intake import load_dataset, load_sample_claim
from vericlaim.orchestrator import Orchestrator

RUNS = ROOT / "results" / "runs"


def test_replay_of_archived_claims_gives_same_decision_and_fingerprint(upstream_schema):
    orch = Orchestrator(backoff_s=0.0)
    claims = load_dataset(DATASET) + [load_sample_claim(SAMPLE, DATASET / "policies.json")]
    for claim in claims:
        archive = RUNS / claim.claim_id
        record = json.loads((archive / "decision_record.json").read_text(encoding="utf-8"))
        archived_decision = json.loads((archive / "decision.json").read_text(encoding="utf-8"))
        replay = orch.run(claim)
        assert replay.decision.model_dump(mode="json") == archived_decision == record["decision"]
        assert fingerprint(replay.store) == record["evidence_store_sha256"]
        assert verify_archive(archive)["match"]                      # archived store hashes to the recorded value
        # the fingerprint lives in the decision file, not in the EvidenceStore: upstream schema unchanged
        store = json.loads((archive / "evidence_store.json").read_text(encoding="utf-8"))
        assert "evidence_store_sha256" not in json.dumps(store)
        jsonschema.validate(store, upstream_schema)


def test_fingerprint_changes_when_one_evidence_changes():
    run = Orchestrator(backoff_s=0.0).run(load_dataset(DATASET)[0])
    contract = run.store.to_contract()
    before = fingerprint_contract(contract)
    contract["evidences"][0]["confidence"] = 0.5
    assert fingerprint_contract(contract) != before
