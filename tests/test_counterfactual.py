"""Leave-one-out counterfactuals: what would change the decision, effective support of citations."""
from conftest import DATASET
from vericlaim.intake import load_dataset
from vericlaim.orchestrator import Orchestrator

ORCH = Orchestrator(backoff_s=0.0)
RUNS = {c.claim_id: ORCH.run(c) for c in load_dataset(DATASET)}


def test_covered_case_every_citation_is_effective():
    x = ORCH.explain(RUNS["CLM-SYN-001"])
    assert x["effective_support_rate"] == 1.0 and x["decisive_uncited"] == []
    by = {r["item"]: r for r in x["items"]}
    assert by["ev-pdf-estimate-amount"]["counterfactual"]["route"] == "human_review"   # C-03 without estimate
    assert by["ev-policy-deductible"]["counterfactual"]["decision"] == "covered"       # still covered, needs review
    assert any(s.startswith("Sans ev-pdf-estimate-amount") for s in x["what_would_change_the_decision"])


def test_fraud_case_contradictions_are_individually_redundant():
    x = ORCH.explain(RUNS["CLM-SYN-003"])
    # either contradiction alone still triggers the fraud review: each is redundant, not irrelevant
    assert {"ev-pdf-estimate-date", "ev-form-declared-amount"} <= set(x["redundant_citations"])
    assert x["decisive_uncited"] == []


def test_ablation_never_reads_raw_files(monkeypatch):
    import builtins
    run = RUNS["CLM-SYN-004"]
    monkeypatch.setattr(builtins, "open", lambda *a, **k: (_ for _ in ()).throw(PermissionError("raw")))
    x = ORCH.explain(run)
    assert x["n_cited"] == 4 and x["decisive_uncited"] == []
