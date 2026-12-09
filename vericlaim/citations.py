"""Citation validator: the gate every decision must pass before it leaves the arbiter.

Two citation families are accepted in ``Decision.citations``:

* evidence ids (``ev-...``): must exist in the EvidenceStore of *this* claim;
* clause ids (``C-xx``): validated at three levels
    1. the clause exists in the contract index;
    2. the clause was actually retrieved for this claim (an ``ev-clause-c-xx``
       contract evidence written by the RAG step is present in the store);
    3. the clause polarity (covers / excludes / requires_review / amount_rule)
       is compatible with the conclusion that cites it.

Any failure yields a ``citation_invalid`` violation; the orchestrator rejects the
output, logs it in the trace, and asks the arbiter to regenerate.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .models import CLAUSE_ID_RE, EVIDENCE_ID_RE, Decision, EvidenceStore

# Which clause polarities may justify which conclusion.
POLARITY_COMPAT: dict[str, set[str]] = {
    "covered": {"covers", "amount_rule"},
    "not_covered": {"excludes", "covers"},  # "covers" when its condition is shown to fail
    "undetermined": {"requires_review", "covers"},
}

# Evidence kinds that can legitimately support each conclusion (soft "supports" metric).
SUPPORTING_KINDS: dict[str, set[str]] = {
    "covered": {"incident_date", "incident_type", "estimate_amount", "estimate_date", "policy_coverage",
                "policy_deductible", "policy_window", "image_damage", "clause", "declared_amount"},
    "not_covered": {"incident_type", "policy_coverage", "policy_window", "incident_date", "clause",
                    "estimate_zone"},
    "undetermined": {"incident_type", "incident_date", "estimate_amount", "estimate_date", "declared_amount",
                     "image_damage", "missing_evidence", "policy_coverage", "clause", "quality",
                     "estimate_zone", "image_quality", "document_quality", "intake_issue", "intake_invalid",
                     "policy_window", "description", "estimate_date", "estimate_amount_conflict",
                     "duplicate_attachment"},
}


def clause_evidence_id(clause_id: str) -> str:
    return "ev-clause-" + clause_id.lower()


@dataclass
class CitationReport:
    valid: bool
    violations: list[str] = field(default_factory=list)
    n_citations: int = 0
    n_existing: int = 0
    n_supporting: int = 0

    @property
    def existing_rate(self) -> float:
        return self.n_existing / self.n_citations if self.n_citations else 0.0

    @property
    def supporting_rate(self) -> float:
        return self.n_supporting / self.n_citations if self.n_citations else 0.0


def validate_citations(decision: Decision, store: EvidenceStore, clause_index: dict[str, dict]) -> CitationReport:
    """Validate every citation of ``decision`` against ``store`` and ``clause_index``.

    ``clause_index`` maps clause id -> {"polarity": str, ...} (see rag.contract_index).
    """
    rep = CitationReport(valid=True, n_citations=len(decision.citations))
    if not decision.citations:
        rep.valid = False
        rep.violations.append("decision has no citation")
        return rep

    store_ids = store.ids()
    allowed_pol = POLARITY_COMPAT.get(decision.decision, set())
    has_evidence_cite = False
    for cid in decision.citations:
        if EVIDENCE_ID_RE.match(cid):
            has_evidence_cite = True
            ev = store.get(cid)
            if ev is None:
                rep.violations.append(f"{cid}: evidence id absent from EvidenceStore")
                continue
            rep.n_existing += 1
            if ev.attributes.get("kind") in SUPPORTING_KINDS.get(decision.decision, set()):
                rep.n_supporting += 1
        elif CLAUSE_ID_RE.match(cid):
            clause = clause_index.get(cid)
            if clause is None:  # level 1
                rep.violations.append(f"{cid}: clause does not exist in contract index")
                continue
            if clause_evidence_id(cid) not in store_ids:  # level 2
                rep.violations.append(f"{cid}: clause was not retrieved for this claim")
                continue
            rep.n_existing += 1
            if clause["polarity"] not in allowed_pol:  # level 3
                rep.violations.append(
                    f"{cid}: polarity '{clause['polarity']}' incompatible with conclusion '{decision.decision}'"
                )
                continue
            rep.n_supporting += 1
        else:
            rep.violations.append(f"{cid}: malformed citation id")

    if not has_evidence_cite:
        rep.violations.append("decision cites no evidence_id (clauses alone are not evidence)")
    rep.valid = not rep.violations
    return rep
