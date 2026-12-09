"""Letter drafter: a French draft letter built from the Decision + EvidenceStore only.

Deterministic template (no LLM by default). Every factual sentence carries its
evidence / clause reference in brackets so the reader can verify it.
"""
from __future__ import annotations

from .models import Decision, EvidenceStore

HEADER = ("PROJET DE LETTRE - genere automatiquement par un prototype sur donnees synthetiques. "
          "Ne constitue pas une decision d'assurance reelle.")


def draft_letter(decision: Decision, store: EvidenceStore) -> str:
    lines = [HEADER, "", f"Objet : votre dossier de sinistre {decision.claim_id}", "", "Madame, Monsieur,", ""]
    refs = " ".join(f"[{c}]" for c in decision.citations)
    if decision.decision == "covered" and decision.route == "automatic":
        lines.append(f"Nous avons le plaisir de vous informer que votre sinistre est pris en charge. "
                     f"Le montant eligible est de {decision.eligible_amount_eur:g} EUR, franchise deduite. {refs}")
    elif decision.decision == "covered":
        lines.append("Votre sinistre releve a priori de votre garantie. Avant tout reglement, un gestionnaire "
                     f"doit valider certains elements de votre dossier. {refs}")
    elif decision.decision == "not_covered":
        lines.append(f"Apres examen, nous ne sommes pas en mesure de prendre en charge ce sinistre au titre de votre "
                     f"contrat. {refs}")
    elif decision.route == "fraud_review":
        lines.append("Votre dossier necessite des verifications complementaires avant toute decision. Ces "
                     "verifications sont une etape normale de controle et ne prejugent pas de la suite donnee "
                     f"a votre demande. {refs}")
    else:
        lines.append("Votre dossier est incomplet ou necessite l'examen d'un gestionnaire. Nous reviendrons vers "
                     f"vous rapidement, le cas echeant pour vous demander des pieces complementaires. {refs}")
        missing = [e.attributes.get("missing") for e in store.by_kind("missing_evidence")]
        if "repair_estimate" in missing:
            lines.append("Piece demandee : un devis de reparation detaille.")
        if "photos" in missing or store.by_kind("image_quality"):
            lines.append("Piece demandee : des photos nettes du dommage.")
    lines += ["", "Motif : " + decision.explanation, "", "Nous restons a votre disposition.",
              "Le service sinistres (prototype VeriClaim)"]
    return "\n".join(lines)
