"""Duplicate detection fires on the organisers' data: the 4 cases share one repair estimate."""
from conftest import DATASET
from vericlaim.history import ClaimHistory
from vericlaim.intake import load_dataset
from vericlaim.orchestrator import Orchestrator


def test_duplicate_estimate_detected_on_provided_cases(expected_results, tmp_path):
    hist = ClaimHistory(tmp_path / "history.json")
    orch = Orchestrator(history=hist, backoff_s=0.0)
    runs = {c.claim_id: orch.run(c) for c in load_dataset(DATASET)}
    dup = {cid: {e.attributes["file"]: e.attributes["previously_seen_in"] for e in r.store.by_kind("duplicate_attachment")}
           for cid, r in runs.items()}
    assert dup["CLM-SYN-001"] == {} and dup["CLM-SYN-002"] == {}
    assert dup["CLM-SYN-003"] == {"repair-estimate.txt": ["CLM-SYN-001"], "damage-left-side.svg": ["CLM-SYN-001"]}
    assert dup["CLM-SYN-004"] == {"repair-estimate.txt": ["CLM-SYN-001", "CLM-SYN-003"]}
    assert any(s["code"] == "document_reused_across_claims" for s in runs["CLM-SYN-003"].store.fraud.signal_details)
    # expected decisions are unchanged (003 already in fraud review, 004 excluded before fraud)
    for cid, r in runs.items():
        e = expected_results[cid]
        assert (r.decision.decision, r.decision.route, r.decision.fraud_risk) == (e["coverage_decision"], e["route"], e["fraud_risk"])
    # persistent register, and a claim never matches itself when re-run
    assert (tmp_path / "history.json").exists()
    again = Orchestrator(history=ClaimHistory(tmp_path / "history.json"), backoff_s=0.0).run(load_dataset(DATASET)[0])
    assert {e.attributes["file"] for e in again.store.by_kind("duplicate_attachment")} == {"repair-estimate.txt", "damage-left-side.svg"}
    assert all("CLM-SYN-001" not in e.attributes["previously_seen_in"] for e in again.store.by_kind("duplicate_attachment"))
