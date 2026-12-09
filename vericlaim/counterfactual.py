"""Leave-one-out counterfactual explanation over the EvidenceStore.

For each evidence (and each retrieved clause) we remove it, replay the store-only part of the
pipeline (consistency -> contract RAG -> fraud -> blind arbiter) and compare the outcome
(decision, route, eligible amount, fraud risk). Raw attachments are never re-read: this works
on the EvidenceStore alone, like the arbiter.

Outputs
  * "what would change the decision": the evidences whose absence changes the outcome;
  * effective support rate: share of the decision's citations whose removal changes the
    outcome (RESULTS_EXPECTATIONS: "citations qui soutiennent effectivement la conclusion").
    A cited evidence that does not flip the outcome on its own is REDUNDANT (another evidence
    supports the same conclusion), not necessarily irrelevant;
  * decisive but uncited evidences (should be rare: the arbiter should cite what matters).
"""
from __future__ import annotations

from . import arbiter, consistency, fraud
from .models import EvidenceStore
from .rag import retrieve_into_store


def _outcome(d) -> tuple:
    return d.decision, d.route, d.eligible_amount_eur, d.fraud_risk


def _replay(evidences, claim_id, index, thresholds, gbm=None, keep_clauses=None):
    st = EvidenceStore(claim_id=claim_id)
    for e in evidences:
        st.add(e.model_copy(deep=True))
    st.consistency = consistency.audit(st)
    if keep_clauses is None:
        retrieve_into_store(index, st)
    else:
        for c in keep_clauses:
            st.add(c.model_copy(deep=True))
    st.fraud = fraud.aggregate(st)
    if gbm is not None:
        gbm.apply(st)
    return arbiter.decide(st, thresholds)


def explain(store: EvidenceStore, decision, index, thresholds: dict, gbm=None) -> dict:
    base = _outcome(decision)
    clauses = [e for e in store.evidences if e.attributes.get("kind") == "clause"]
    facts = [e for e in store.evidences if e.attributes.get("kind") != "clause"]
    cited = set(decision.citations)
    rows = []
    for e in facts:
        d = _replay([x for x in facts if x.evidence_id != e.evidence_id], store.claim_id, index, thresholds, gbm)
        rows.append((e.evidence_id, e.evidence_id in cited, d))
    for c in clauses:
        cid = c.attributes["clause_id"]
        d = _replay(facts, store.claim_id, index, thresholds, gbm,
                    keep_clauses=[x for x in clauses if x.evidence_id != c.evidence_id])
        rows.append((cid, cid in cited, d))
    out = []
    for item, is_cited, d in rows:
        changed = _outcome(d) != base
        out.append({"item": item, "cited": is_cited, "changed": changed,
                    "counterfactual": {"decision": d.decision, "route": d.route, "eligible_amount_eur": d.eligible_amount_eur,
                                       "fraud_risk": d.fraud_risk} if changed else None})
    cited_rows = [r for r in out if r["cited"]]
    decisive = [r for r in out if r["changed"]]
    sentences = [f"Sans {r['item']} : {r['counterfactual']['decision']} / {r['counterfactual']['route']}"
                 + (f", montant {r['counterfactual']['eligible_amount_eur']}" if r['counterfactual']['eligible_amount_eur'] is not None else "")
                 + f", risque {r['counterfactual']['fraud_risk']}." for r in decisive]
    return {
        "items": out,
        "what_would_change_the_decision": sentences,
        "n_cited": len(cited_rows),
        "n_cited_effective": sum(r["changed"] for r in cited_rows),
        "effective_support_rate": round(sum(r["changed"] for r in cited_rows) / len(cited_rows), 4) if cited_rows else None,
        "redundant_citations": [r["item"] for r in cited_rows if not r["changed"]],
        "decisive_uncited": [r["item"] for r in out if r["changed"] and not r["cited"]],
    }
