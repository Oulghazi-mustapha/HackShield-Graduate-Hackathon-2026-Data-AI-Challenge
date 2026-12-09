"""Optional FastAPI layer (skipped when fastapi/httpx are not installed)."""
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

from vericlaim.api import app  # noqa: E402

client = TestClient(app)


def test_health_and_cases():
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/cases").json() == ["CLM-SYN-001", "CLM-SYN-002", "CLM-SYN-003", "CLM-SYN-004"]


def test_run_provided_case_matches_cli(expected_results):
    for cid, e in expected_results.items():
        d = client.post(f"/cases/{cid}").json()["decision"]
        assert (d["decision"], d["route"], d["fraud_risk"]) == (e["coverage_decision"], e["route"], e["fraud_risk"])
    assert client.post("/cases/NOPE").status_code == 404


def test_post_claim_invalid_input_and_path_confinement():
    r = client.post("/claims", json={"domain": "auto", "attachments": []}).json()
    assert "invalid_input" in r["error_states"] and r["decision"]["route"] == "human_review"
    bad = {"claim_id": "X", "incident": {"date": "2026-11-17", "type": "collision"},
           "attachments": ["../../../../Windows/win.ini"]}
    assert client.post("/claims", json=bad).status_code == 400
    ok = {"claim_id": "API-1", "policy_id": "POL-SYN-AUTO-001", "estimated_amount_eur": 1850,
          "incident": {"date": "2026-11-17", "type": "collision", "description": "Lateral impact while parking."},
          "attachments": ["../sample-claim/damage-left-side.svg", "../sample-claim/repair-estimate.txt"]}
    d = client.post("/claims", json=ok).json()["decision"]
    assert (d["decision"], d["route"], d["eligible_amount_eur"]) == ("covered", "automatic", 1550.0)
