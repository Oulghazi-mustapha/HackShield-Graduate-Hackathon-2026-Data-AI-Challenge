"""Form specialist: turns the normalised claim form into typed evidences."""
from __future__ import annotations

from ..classify import classify_peril, zones_in_text
from ..models import Evidence, NormalizedClaim
from ..security import quarantine_claim, screen
from .base import AgentResult


class FormAgent:
    name = "form_agent"

    def run(self, claim: NormalizedClaim) -> AgentResult:
        ref = claim.source_ref
        evs: list[Evidence] = []
        issues: list[str] = []
        ptr = "#/incident" if claim.source_format == "sample-claim" else "/incident"

        if claim.incident_date:
            evs.append(Evidence(
                evidence_id="ev-form-incident-date", source_type="form", source_ref=f"{ref}{ptr}/date",
                claim=f"La date du sinistre declaree est le {claim.incident_date.isoformat()}.",
                confidence=1.0, attributes={"kind": "incident_date", "incident_date": claim.incident_date.isoformat()},
                produced_by=self.name))
        else:
            issues.append("incident date missing or invalid")

        peril = classify_peril(claim.incident_type, claim.description)
        evs.append(Evidence(
            evidence_id="ev-form-incident-type", source_type="form",
            source_ref=f"{ref}{ptr}/type" if claim.incident_type else f"{ref}{ptr}/description",
            claim=f"Le sinistre est classe comme '{peril['peril']}' (methode : {peril['method']}).",
            confidence=float(peril["confidence"]),
            attributes={"kind": "incident_type", **peril}, produced_by=self.name))
        if peril["peril"] == "unknown":
            issues.append("incident type could not be classified")

        if claim.declared_amount_eur is not None:
            evs.append(Evidence(
                evidence_id="ev-form-declared-amount", source_type="form",
                source_ref=f"{ref}#/incident/estimated_amount_eur" if claim.source_format == "sample-claim"
                else f"{ref}/estimated_amount_eur",
                claim=f"Le montant declare par l'assure est de {claim.declared_amount_eur:g} EUR.",
                confidence=1.0, attributes={"kind": "declared_amount", "amount_eur": claim.declared_amount_eur},
                produced_by=self.name))
        else:
            issues.append("declared amount missing")

        inj = screen(claim.description)
        if inj:
            # not an extraction failure: the quarantine is reported by its own trace event (injection_screen)
            evs.append(Evidence(
                evidence_id="ev-form-description-untrusted-text", source_type="form", source_ref=f"{ref}{ptr}/description",
                claim=quarantine_claim("La description du sinistre", inj), confidence=1.0,
                attributes={"kind": "untrusted_instruction", "findings": inj, "untrusted": True}, produced_by=self.name))
        if claim.description:
            z = sorted(zones_in_text(claim.description))
            evs.append(Evidence(
                evidence_id="ev-form-description", source_type="form", source_ref=f"{ref}{ptr}/description",
                claim=("Description declaree (texte mis en quarantaine, voir ev-form-description-untrusted-text)."
                       if inj else f"Description declaree : \"{claim.description}\""),
                confidence=1.0, attributes={"kind": "description", "text": None if inj else claim.description, "zones": z},
                produced_by=self.name))

        if claim.declared_at:
            evs.append(Evidence(
                evidence_id="ev-form-declared-at", source_type="form", source_ref=f"{ref}#/declared_at",
                claim=f"Le sinistre a ete declare le {claim.declared_at.isoformat()}.",
                confidence=1.0, attributes={"kind": "declared_at", "declared_at": claim.declared_at.isoformat()},
                produced_by=self.name))

        # Intake issues must reach the arbiter, and the arbiter only reads the store.
        for i, issue in enumerate(claim.intake_issues, start=1):
            evs.append(Evidence(
                evidence_id=f"ev-form-intake-issue-{i}", source_type="form", source_ref=f"{ref}#intake",
                claim=f"Anomalie de reception : {issue}", confidence=1.0,
                attributes={"kind": "intake_issue", "issue": issue,
                            "policy_reference": "policy" in issue.lower()}, produced_by=self.name))

        status = "ok" if not issues else "partial"
        return AgentResult(agent=self.name, status=status, evidences=evs, issues=issues)
