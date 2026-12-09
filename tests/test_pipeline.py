"""Mandatory tests: 4 synthetic cases, blind arbiter, invented citation, degraded cases, schema."""
import ast
import builtins
import io
import json
import os
import pathlib
import shutil

import jsonschema
import pytest

from conftest import DATASET, ROOT, SAMPLE
from vericlaim import arbiter as arbiter_mod
from vericlaim import consistency, fraud
from vericlaim.agents import DocumentAgent, FormAgent, ImageAgent, PolicyAgent
from vericlaim.agents.image_agent import GeometricSvgBackend
from vericlaim.citations import validate_citations
from vericlaim.faults import (AlwaysBrokenArbiter, HallucinatingArbiter, MalformedArbiter, RateLimitedArbiter,
                              RateLimitedImageBackend, UnavailableImageBackend, WrongPolarityArbiter)
from vericlaim.intake import load_dataset, load_policies, load_sample_claim, normalize_claim
from vericlaim.models import Decision, EvidenceStore
from vericlaim.orchestrator import Orchestrator
from vericlaim.perturb import PERTURBATIONS, perturb
from vericlaim.rag import ContractIndex, retrieve_into_store

ORCH = Orchestrator(backoff_s=0.0)
RAW_CASES = {c["claim_id"]: c for c in json.loads((DATASET / "claims.json").read_text(encoding="utf-8"))}
POLICIES = load_policies(DATASET / "policies.json")


@pytest.fixture(scope="module")
def runs():
    return {c.claim_id: ORCH.run(c) for c in load_dataset(DATASET)}


# ---------------------------------------------------------------- 1. the four cases
@pytest.mark.parametrize("cid", ["CLM-SYN-001", "CLM-SYN-002", "CLM-SYN-003", "CLM-SYN-004"])
def test_four_synthetic_cases_match_expected_results(runs, expected_results, cid):
    d, exp = runs[cid].decision, expected_results[cid]
    assert d.decision == exp["coverage_decision"]
    assert d.route == exp["route"]
    assert d.fraud_risk == exp["fraud_risk"]
    assert set(exp["required_citations"]) <= set(d.citations)
    assert d.citations and all(c.startswith(("ev-", "C-")) for c in d.citations)


def test_case_001_eligible_amount_is_estimate_minus_deductible(runs):
    d = runs["CLM-SYN-001"].decision
    assert d.eligible_amount_eur == 1550 and d.route == "automatic" and not d.needs_human_review


def test_case_002_missing_estimate_is_unknown_not_low(runs):
    r = runs["CLM-SYN-002"]
    assert r.store.fraud.evaluable is False and r.decision.fraud_risk == "unknown"
    assert "ev-form-missing-repair-estimate" in r.decision.citations


def test_case_003_flags_both_strong_signals_without_accusing(runs):
    r = runs["CLM-SYN-003"]
    codes = {s["code"] for s in r.store.fraud.signal_details}
    assert {"estimate_predates_incident", "amount_inflation_strong"} <= codes
    assert r.decision.decision == "undetermined"  # no automatic accusation / refusal
    assert "preuve de fraude" in r.decision.explanation


def test_case_004_exclusion_judged_before_fraud(runs):
    r = runs["CLM-SYN-004"]
    assert r.store.fraud.signal_details, "signals are still computed and kept for transparency"
    assert r.decision.decision == "not_covered" and r.decision.route == "automatic"
    steps = [s["step"] for s in r.decision.reasoning_steps]
    assert "fraud_review" not in steps and steps[-1] == "coverage_eligibility"


def test_every_decision_cites_only_existing_evidence(runs):
    for r in runs.values():
        rep = validate_citations(r.decision, r.store, ORCH.clause_index)
        assert rep.valid and rep.existing_rate == 1.0, rep.violations


# ---------------------------------------------------------------- 2. blind arbiter
def test_arbiter_module_cannot_read_raw_files():
    tree = ast.parse(pathlib.Path(arbiter_mod.__file__).read_text(encoding="utf-8"))
    imported = {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    imported |= {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    forbidden = {"pathlib", "intake", "agents", "shutil", "io"}
    assert not any(any(f == m.split(".")[-1] or m.startswith(f) for f in forbidden) for m in imported), imported
    src = pathlib.Path(arbiter_mod.__file__).read_text(encoding="utf-8")
    assert "open(" not in src and "read_text" not in src


def test_arbiter_decides_with_raw_attachments_unavailable(tmp_path, monkeypatch, expected_results):
    # 1) specialists run on a private copy of the raw pieces
    work = tmp_path / "case"
    shutil.copytree(SAMPLE, work / "sample-claim")
    (work / "ds").mkdir()
    raw = dict(RAW_CASES["CLM-SYN-003"])
    raw["attachments"] = [a.replace("../sample-claim/", "../sample-claim/") for a in raw["attachments"]]
    claim = normalize_claim(raw, work / "ds", POLICIES)
    store = EvidenceStore(claim_id=claim.claim_id)
    for agent in (FormAgent(), PolicyAgent(), DocumentAgent(), ImageAgent()):
        for ev in agent.run(claim).evidences:
            store.add(ev)
    store.consistency = consistency.audit(store)
    retrieve_into_store(ORCH.index, store)
    store.fraud = fraud.aggregate(store)
    # 2) raw pieces become unavailable: deleted AND any file access raises
    shutil.rmtree(work)
    assert not any(pathlib.Path(a.path).exists() for a in claim.attachments)

    def boom(*a, **k):
        raise PermissionError("raw attachments are not available to the arbiter")
    monkeypatch.setattr(builtins, "open", boom)
    monkeypatch.setattr(io, "open", boom)
    monkeypatch.setattr(os, "open", boom)
    monkeypatch.setattr(pathlib.Path, "read_text", boom)
    monkeypatch.setattr(pathlib.Path, "read_bytes", boom)
    # 3) the arbiter still decides, from the store alone
    decision = arbiter_mod.decide(store, fraud.DEFAULT_THRESHOLDS)
    monkeypatch.undo()
    exp = expected_results["CLM-SYN-003"]
    assert (decision.decision, decision.route, decision.fraud_risk) == (exp["coverage_decision"], exp["route"], exp["fraud_risk"])
    assert validate_citations(decision, store, ORCH.clause_index).valid


# ---------------------------------------------------------------- 3. invented citation
def test_invented_citation_is_rejected_then_regenerated():
    case = load_dataset(DATASET)[0]
    orch = Orchestrator(arbiter=HallucinatingArbiter(n_bad=1), backoff_s=0.0)
    r = orch.run(case)
    rejected = [t for t in r.trace if t.step == "citation_validator" and t.status == "rejected"]
    assert len(rejected) == 1 and rejected[0].error_state.value == "citation_invalid"
    assert "ev-invented-witness-statement" in rejected[0].detail
    assert r.regenerations == 1 and r.citation_rejections == 1
    assert "ev-invented-witness-statement" not in r.decision.citations
    assert r.decision.decision == "covered" and "citation_invalid" in r.error_states
    assert validate_citations(r.decision, r.store, orch.clause_index).valid


def test_wrong_polarity_clause_is_rejected():
    case = load_dataset(DATASET)[0]
    r = Orchestrator(arbiter=WrongPolarityArbiter(n_bad=1), backoff_s=0.0).run(case)
    rej = [t for t in r.trace if t.status == "rejected"]
    assert rej and ("polarity" in rej[0].detail or "not retrieved" in rej[0].detail)
    assert "C-02" not in r.decision.citations


def test_validator_rejects_unknown_and_unretrieved_clauses(runs):
    r = runs["CLM-SYN-001"]
    base = r.decision.model_dump()
    for bad, why in (("C-99", "does not exist"), ("C-03", "not retrieved"), ("ev-nope", "absent")):
        d = Decision.model_validate({**base, "citations": base["citations"] + [bad]})
        rep = validate_citations(d, r.store, ORCH.clause_index)
        assert not rep.valid and any(why in v for v in rep.violations)


def test_malformed_output_is_regenerated_and_rate_limit_is_retried():
    case = load_dataset(DATASET)[0]
    r = Orchestrator(arbiter=MalformedArbiter(n_bad=2), backoff_s=0.0).run(case)
    assert r.schema_errors == 2 and r.decision.decision == "covered"
    r2 = Orchestrator(arbiter=RateLimitedArbiter(n_bad=2), backoff_s=0.0).run(case)
    assert [t.status for t in r2.trace if t.step == "arbiter"][:2] == ["retry", "retry"]
    assert r2.schema_errors == 0 and r2.decision.decision == "covered"
    r3 = Orchestrator(arbiter=AlwaysBrokenArbiter(), backoff_s=0.0).run(case)
    assert r3.decision.decision == "covered" and any("falling back" in t.detail for t in r3.trace)


# ---------------------------------------------------------------- 4. perturbations
@pytest.mark.parametrize("name", sorted(PERTURBATIONS))
def test_perturbations_of_clean_case_never_crash_and_match_contract(tmp_path, name):
    p = perturb(RAW_CASES["CLM-SYN-001"], DATASET, tmp_path / name, name)
    assert p is not None
    arb = {"hallucinate": HallucinatingArbiter(), "malformed": MalformedArbiter(),
           "rate_limited": RateLimitedArbiter()}.get(p.arbiter_fault)
    img = {"rate_limited": RateLimitedImageBackend(GeometricSvgBackend()),
           "unavailable": UnavailableImageBackend()}.get(p.image_fault)
    orch = Orchestrator(arbiter=arb, image_backend=img, backoff_s=0.0)
    r = orch.run(p.raw, base_dir=p.workdir, policies=POLICIES)
    exp = p.expected
    if exp.get("same_as_clean"):
        exp = {**exp, "decision": "covered", "route": "automatic"}
    assert r.decision.decision == exp["decision"], (name, r.decision.explanation)
    assert r.decision.route == exp["route"], (name, r.decision.explanation)
    if "fraud_risk" in exp:
        assert r.decision.fraud_risk == exp["fraud_risk"]
    if "citation" in exp:
        assert exp["citation"] in r.decision.citations
    if "error_state" in exp:
        assert exp["error_state"] in r.error_states, r.error_states
    assert validate_citations(r.decision, r.store, orch.clause_index).valid


# ---------------------------------------------------------------- 5. schema
def test_run_outputs_validate_against_upstream_schema(upstream_schema, runs, tmp_path):
    for r in runs.values():
        jsonschema.validate(r.store.to_contract(), upstream_schema)
    demo = ORCH.run(load_sample_claim(SAMPLE, DATASET / "policies.json"))
    jsonschema.validate(demo.store.to_contract(), upstream_schema)
    saved = demo.save(tmp_path)
    jsonschema.validate(json.loads((saved / "evidence_store.json").read_text(encoding="utf-8")), upstream_schema)


def test_upstream_schema_file_is_unmodified():
    s = json.loads((ROOT / "contracts" / "evidence-store.schema.json").read_text(encoding="utf-8"))
    assert s["required"] == ["claim_id", "domain", "evidences", "fraud", "consistency"]
    assert s["properties"]["evidences"]["items"]["properties"]["evidence_id"]["pattern"] == "^ev-[a-z0-9-]+$"
