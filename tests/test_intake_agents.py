import json
import shutil

import jsonschema

from conftest import DATASET, SAMPLE
from vericlaim.agents import DocumentAgent, FormAgent, ImageAgent, PolicyAgent
from vericlaim.intake import IntakeError, load_dataset, load_sample_claim, normalize_claim, normalize_coverage
from vericlaim.models import EvidenceStore


def _store_for(claim):
    store = EvidenceStore(claim_id=claim.claim_id)
    for agent in (FormAgent(), PolicyAgent(), DocumentAgent(), ImageAgent()):
        for ev in agent.run(claim).evidences:
            store.add(ev)
    return store


def test_both_formats_are_normalised():
    sample = load_sample_claim(SAMPLE, DATASET / "policies.json")
    cases = load_dataset(DATASET)
    assert sample.source_format == "sample-claim" and sample.declared_amount_eur == 1850
    assert [c.claim_id for c in cases] == ["CLM-SYN-001", "CLM-SYN-002", "CLM-SYN-003", "CLM-SYN-004"]
    assert cases[0].policy.deductible_eur == 300 and cases[0].declared_amount_eur == 1850
    assert "collision_damage" in sample.policy.coverage  # "dommages collision" -> code


def test_unknown_policy_falls_back_to_inline_and_is_flagged():
    sample = load_sample_claim(SAMPLE, DATASET / "policies.json")
    assert sample.policy.source == "inline"
    assert any("POL-SYN-001 not found" in i for i in sample.intake_issues)


def test_coverage_synonyms():
    assert normalize_coverage("dommages collision")[0] == ["collision_damage"]
    assert normalize_coverage(["third_party_liability"])[0] == ["third_party_liability"]
    assert normalize_coverage(["bris de glace", "unknown thing"]) == (["glass"], ["unknown thing"])


def test_invalid_payload_raises_intake_error(tmp_path):
    for bad in ([], {"domain": "auto"}, {"claim_id": "X", "domain": "home"}):
        try:
            normalize_claim(bad, tmp_path)
        except IntakeError:
            continue
        raise AssertionError(f"accepted invalid payload {bad}")


def test_specialists_reproduce_reference_evidence_ids():
    sample = load_sample_claim(SAMPLE, DATASET / "policies.json")
    store = _store_for(sample)
    expected = json.loads((SAMPLE / "expected-evidence-store.json").read_text(encoding="utf-8"))
    expected_ids = {e["evidence_id"] for e in expected["evidences"] if e["source_type"] != "contract"}
    assert expected_ids <= store.ids()
    left = store.get("ev-image-left-side-damage")
    assert left.attributes["zone"] == "left_front_door" and left.attributes["severity"] == "moderate"
    assert store.get("ev-image-front-bumper-clear").attributes["severity"] == "none"
    assert store.get("ev-pdf-estimate-amount").attributes["amount_eur"] == 1850


def test_evidence_store_validates_against_upstream_schema(upstream_schema):
    for claim in [load_sample_claim(SAMPLE, DATASET / "policies.json"), *load_dataset(DATASET)]:
        jsonschema.validate(_store_for(claim).to_contract(), upstream_schema)


def test_missing_and_corrupt_attachments_do_not_crash(tmp_path):
    shutil.copy(SAMPLE / "damage-left-side.svg", tmp_path / "a.svg")
    (tmp_path / "blank.svg").write_text("", encoding="utf-8")
    (tmp_path / "broken.svg").write_text("<svg><rect", encoding="utf-8")
    raw = {"claim_id": "CLM-T-1", "policy_id": "P", "incident": {"date": "2026-11-01", "type": "collision"},
           "estimated_amount_eur": 1000, "attachments": ["a.svg", "blank.svg", "broken.svg", "gone.txt", "x.exe"]}
    claim = normalize_claim(raw, tmp_path, {})
    assert any("unsupported file type" in i for i in claim.intake_issues)
    assert any("file not found" in i for i in claim.intake_issues)
    res = ImageAgent().run(claim)
    statuses = [f["status"] for f in res.details["findings"]]
    assert statuses == ["ok", "low_quality", "extraction_failed"]
    doc = DocumentAgent().run(claim)
    assert doc.status == "extraction_failed"
