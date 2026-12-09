"""Policy specialist: writes the policy terms that apply to this claim as contract evidences."""
from __future__ import annotations

from ..models import Evidence, NormalizedClaim
from .base import AgentResult


class PolicyAgent:
    name = "policy_agent"

    def run(self, claim: NormalizedClaim) -> AgentResult:
        pol = claim.policy
        ref = f"{pol.source}#{pol.policy_id or 'unknown'}"
        if pol.source == "missing":
            return AgentResult(agent=self.name, status="extraction_failed", issues=["no policy available"])
        verified = pol.source == "policies.json"
        conf = 0.99 if verified else 0.8  # inline policy is unverified against the register
        evs = [
            Evidence(
                evidence_id="ev-policy-coverage", source_type="contract", source_ref=f"{ref}/coverage",
                claim=(f"La police {pol.policy_id} ({pol.product or 'produit inconnu'}) couvre : "
                       f"{', '.join(pol.coverage) or 'aucune garantie reconnue'}."),
                confidence=conf,
                attributes={"kind": "policy_coverage", "coverage": pol.coverage, "policy_id": pol.policy_id,
                            "product": pol.product, "source": pol.source, "verified_in_register": verified},
                produced_by=self.name),
        ]
        issues = []
        if pol.deductible_eur is not None:
            evs.append(Evidence(
                evidence_id="ev-policy-deductible", source_type="contract", source_ref=f"{ref}/deductible_eur",
                claim=f"La franchise de la police est de {pol.deductible_eur:g} EUR.", confidence=conf,
                attributes={"kind": "policy_deductible", "deductible_eur": pol.deductible_eur}, produced_by=self.name))
        else:
            issues.append("deductible unknown")
        if pol.effective_from and pol.effective_to:
            evs.append(Evidence(
                evidence_id="ev-policy-window", source_type="contract", source_ref=f"{ref}/effective_dates",
                claim=f"La police est valide du {pol.effective_from.isoformat()} au {pol.effective_to.isoformat()}.",
                confidence=conf,
                attributes={"kind": "policy_window", "effective_from": pol.effective_from.isoformat(),
                            "effective_to": pol.effective_to.isoformat()}, produced_by=self.name))
        else:
            issues.append("policy validity window unknown")
        return AgentResult(agent=self.name, status="ok" if not issues else "partial", evidences=evs, issues=issues)
