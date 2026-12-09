"""Blind arbiter: decides from the validated EvidenceStore ONLY.

This module deliberately imports nothing that can read files (no intake, no agents, no
pathlib/open): its single input is an ``EvidenceStore`` object plus numeric thresholds.
A test runs it with the raw attachments deleted and ``open`` patched to raise.

Decision order (explicit, documented, and the same for every claim):

  0. input sufficiency     -> missing incident date / peril / policy  => human_review
  1. coverage eligibility  -> exclusion (C-02), guarantee absent or outside validity
                              window (C-01 condition fails)          => not_covered, automatic
  2. evidence completeness -> no readable estimate or no usable photo (C-03)
                                                                     => undetermined, human_review,
                                                                        fraud risk 'unknown'
  3. fraud review          -> material contradiction or score >= t_review (C-04)
                                                                     => undetermined, fraud_review
  4. covered               -> C-01 + C-05: eligible = estimate - deductible; route automatic
                              unless medium risk / unverified policy / low confidence.

Why exclusion before fraud (CLM-SYN-004): if the event is not covered, no indemnity is
at stake, so opening a fraud review would only cost reviewer time; fraud signals are
still computed and kept in the EvidenceStore and the trace for transparency.
"""
from __future__ import annotations

import json
import os
from typing import Any

from .fraud import risk_level
from .models import Decision, ErrorState, EvidenceStore

AUTO_CONFIDENCE_MIN = 0.70
SEVERITY_RANK = {"none": 0, "minor": 1, "moderate": 2, "severe": 3}


class RuleArbiter:
    name = "rule-arbiter"

    def propose(self, store: EvidenceStore, thresholds: dict, feedback: list[str] | None = None) -> dict:
        return decide(store, thresholds).model_dump(mode="json")


def _uniq(xs):
    out = []
    for x in xs:
        if x and x not in out:
            out.append(x)
    return out


def decide(store: EvidenceStore, thresholds: dict) -> Decision:
    E = store.first
    steps: list[dict[str, Any]] = []
    clauses = {e.attributes["clause_id"]: e for e in store.by_kind("clause")}
    peril_ev, inc, cov, win, ded, est = (E("incident_type"), E("incident_date"), E("policy_coverage"),
                                         E("policy_window"), E("policy_deductible"), E("estimate_amount"))
    peril = peril_ev.attributes.get("peril", "unknown") if peril_ev else "unknown"
    fraud = store.fraud
    risk = risk_level(fraud.score, fraud.evaluable, thresholds)
    material = [i for i in store.consistency.issue_details if i["severity"] == "material"]
    signal_ids = [eid for s in fraud.signal_details for eid in s["evidence_ids"]]
    cl = lambda *ids: [c for c in ids if c in clauses]  # noqa: E731 - cite only retrieved clauses

    def mk(decision, route, citations, explanation, conf, *, fraud_risk=None, eligible=None, extra_states=()):
        states = list(extra_states)
        if route != "automatic" and ErrorState.NEEDS_HUMAN_REVIEW not in states:
            states.append(ErrorState.NEEDS_HUMAN_REVIEW)
        return Decision(
            claim_id=store.claim_id, decision=decision, route=route, fraud_score=fraud.score,
            fraud_risk=fraud_risk or risk, fraud_signals=[s["code"] for s in fraud.signal_details],
            eligible_amount_eur=eligible, citations=_uniq(citations), confidence=round(max(0.0, min(conf, 1.0)), 3),
            needs_human_review=route != "automatic", explanation=explanation, reasoning_steps=steps,
            error_states=states, decided_by="rule-arbiter")

    def conf_of(ids):
        vals = [store.get(i).confidence for i in ids if store.get(i) is not None]
        return min(vals) if vals else 0.5

    # ---- 0. input sufficiency ----------------------------------------------------
    gaps = [n for n, ev in (("incident_date", inc), ("policy", cov)) if ev is None]
    if peril == "unknown":
        gaps.append("incident_type")
    if gaps:
        steps.append({"step": "input_sufficiency", "result": "insufficient", "missing": gaps})
        ids = [e.evidence_id for e in store.by_kind("intake_issue") + store.by_kind("intake_invalid")]
        ids += [x.evidence_id for x in (peril_ev, inc, cov) if x]
        return mk("undetermined", "human_review", ids + cl("C-03"),
                  f"Elements indispensables manquants ({', '.join(gaps)}) : le dossier ne peut pas etre arbitre "
                  "automatiquement et est transmis a un gestionnaire.", 0.5, fraud_risk="unknown")
    steps.append({"step": "input_sufficiency", "result": "ok"})

    # ---- 1. coverage eligibility -----------------------------------------------------
    coverage = cov.attributes.get("coverage", [])
    if peril == "mechanical_failure":
        steps.append({"step": "coverage_eligibility", "result": "excluded", "clause": "C-02"})
        if "C-02" in clauses:
            return mk("not_covered", "automatic", [inc.evidence_id, peril_ev.evidence_id, cov.evidence_id, "C-02"],
                      "Panne mecanique sans collision assuree : exclue de la garantie collision (C-02). "
                      "Aucune indemnisation n'etant en jeu, aucune revue fraude n'est ouverte (risque 'low' = "
                      f"aucune exposition financiere) ; le score brut {fraud.score:.2f} et ses signaux "
                      f"({', '.join(s['code'] for s in fraud.signal_details) or 'aucun'}) restent consignes "
                      "dans l'EvidenceStore.",
                      conf_of([peril_ev.evidence_id, cov.evidence_id]) * clauses["C-02"].confidence,
                      fraud_risk="low")
        return mk("undetermined", "human_review", [peril_ev.evidence_id, cov.evidence_id],
                  "Exclusion probable mais la clause d'exclusion n'a pas ete retrouvee : revue humaine.", 0.4)
    if peril == "collision" and "collision_damage" not in coverage:
        steps.append({"step": "coverage_eligibility", "result": "guarantee_absent", "clause": "C-01"})
        if "C-01" in clauses:
            return mk("not_covered", "automatic", [inc.evidence_id, peril_ev.evidence_id, cov.evidence_id, "C-01"],
                      f"La police ne comporte pas la garantie collision (garanties : {', '.join(coverage) or 'aucune'}) ; "
                      "la condition de C-01 n'est pas remplie.", conf_of([peril_ev.evidence_id, cov.evidence_id]),
                      fraud_risk="low")
        return mk("undetermined", "human_review", [peril_ev.evidence_id, cov.evidence_id],
                  "Garantie collision absente mais clause C-01 non retrouvee : revue humaine.", 0.4)
    if win is not None and inc is not None:
        d, lo, hi = inc.attributes["incident_date"], win.attributes["effective_from"], win.attributes["effective_to"]
        if not (lo <= d <= hi):
            steps.append({"step": "coverage_eligibility", "result": "outside_window", "clause": "C-01"})
            if "C-01" in clauses:
                return mk("not_covered", "automatic", [inc.evidence_id, win.evidence_id, peril_ev.evidence_id,
                                                       cov.evidence_id, "C-01"],
                          f"Le sinistre du {d} est hors de la periode de validite de la police ({lo} - {hi}) : "
                          "C-01 ne s'applique pas.", conf_of([inc.evidence_id, win.evidence_id]), fraud_risk="low")
            return mk("undetermined", "human_review", [inc.evidence_id, win.evidence_id],
                      "Sinistre hors periode de validite mais clause C-01 non retrouvee : revue humaine.", 0.4)
    if peril not in ("collision",):
        steps.append({"step": "coverage_eligibility", "result": "no_governing_clause", "peril": peril})
        return mk("undetermined", "human_review", [peril_ev.evidence_id, cov.evidence_id],
                  f"Le peril '{peril}' n'est regi par aucune clause du contrat indexe : un gestionnaire doit statuer.",
                  0.5, fraud_risk="unknown")
    steps.append({"step": "coverage_eligibility", "result": "eligible", "clause": "C-01"})

    # ---- 2. evidence completeness (C-03) ----------------------------------------------
    usable_imgs = store.by_kind("image_damage")
    gaps_ev = store.by_kind("missing_evidence") + store.by_kind("image_quality") + store.by_kind("document_quality")
    incomplete = est is None or not usable_imgs
    if incomplete:
        steps.append({"step": "evidence_completeness", "result": "incomplete", "clause": "C-03",
                      "missing": [e.attributes.get("missing") or e.attributes.get("quality") for e in gaps_ev]})
        why = []
        if est is None:
            why.append("aucun devis lisible : le montant n'est pas chiffrable")
        if not usable_imgs:
            why.append("aucune photo exploitable du dommage")
        iq = [e.attributes.get("quality") for e in store.by_kind("image_quality")]
        extra = [ErrorState.LOW_QUALITY] if "low_quality" in iq else []
        if {"extraction_failed", "unavailable"} & set(iq) or store.by_kind("document_quality"):
            extra.append(ErrorState.EXTRACTION_FAILED)
        observed = [i["message"] for i in material]
        txt = ("Preuves insuffisantes (" + " ; ".join(why) + "). Conformement a C-03, une piece manquante ne "
               "prouve pas une fraude mais impose une revue humaine ; le risque de fraude est 'unknown' (non evalue), "
               "pas 'low'.")
        if observed:
            txt += " Points a verifier par le gestionnaire : " + " ".join(observed)
        return mk("undetermined", "human_review",
                  [e.evidence_id for e in gaps_ev] + [peril_ev.evidence_id] + [e.evidence_id for e in usable_imgs]
                  + cl("C-03"), txt, 0.9 if "C-03" in clauses else 0.5, fraud_risk="unknown",
                  extra_states=extra)
    steps.append({"step": "evidence_completeness", "result": "complete"})

    # ---- 3. fraud review (C-04) ----------------------------------------------------------
    if material or fraud.score >= thresholds["t_review"]:
        steps.append({"step": "fraud_review", "result": "triggered", "clause": "C-04", "score": fraud.score,
                      "material_issues": [i["code"] for i in material]})
        ids = signal_ids + [eid for i in material for eid in i["evidence_ids"]]
        lines = [s["explanation"] for s in fraud.signal_details] or [i["message"] for i in material]
        # cite the gates passed before the fraud step: date/peril/policy (eligibility) and estimate/photo (completeness)
        top_img = max(usable_imgs, key=lambda e: SEVERITY_RANK.get(e.attributes.get("severity"), 0))
        ids = [inc.evidence_id, peril_ev.evidence_id, cov.evidence_id, est.evidence_id, top_img.evidence_id] + ids
        return mk("undetermined", "fraud_review", ids + cl("C-01", "C-04"),
                  "Contradictions materielles detectees : " + " ".join(lines) +
                  f" Score de priorite fraude {fraud.score:.2f}. Conformement a C-04, ces signaux imposent une revue "
                  "fraude mais ne constituent pas une preuve de fraude ; aucune decision de couverture n'est prise "
                  "automatiquement.", conf_of(ids) if ids else 0.6,
                  fraud_risk="high" if fraud.score >= thresholds["t_review"] else "medium")
    steps.append({"step": "fraud_review", "result": "not_triggered", "score": fraud.score, "risk": risk})

    # ---- 4. covered + deductible (C-01, C-05) ---------------------------------------------
    amount = float(est.attributes["amount_eur"])
    damaged = sorted([e for e in usable_imgs if e.attributes.get("severity") != "none"],
                     key=lambda e: -e.confidence)
    cite = [inc.evidence_id, peril_ev.evidence_id, est.evidence_id, cov.evidence_id] + ([ded.evidence_id] if ded else []) \
        + ([win.evidence_id] if win else []) + ([damaged[0].evidence_id] if damaged else []) + cl("C-01", "C-05")
    conf = conf_of([c for c in cite if c.startswith("ev-")])
    reasons_review = []
    if risk == "medium":
        reasons_review.append(f"risque fraude moyen (score {fraud.score:.2f})")
        cite += signal_ids  # the signals that motivate the review are cited too
    if not cov.attributes.get("verified_in_register", True):
        reasons_review.append("police non retrouvee dans le referentiel (police en ligne non verifiee)")
    if win is None:
        reasons_review.append("periode de validite de la police inconnue")
    if ded is None:
        reasons_review.append("franchise inconnue")
    if "C-01" not in clauses or "C-05" not in clauses:
        reasons_review.append("clause de couverture ou de franchise non retrouvee")
    if store.consistency.status == "ambiguous":
        conf *= 0.95
    if conf < AUTO_CONFIDENCE_MIN:
        reasons_review.append(f"confiance {conf:.2f} < {AUTO_CONFIDENCE_MIN}")
    eligible = round(max(0.0, amount - float(ded.attributes["deductible_eur"])), 2) if ded else None
    route = "human_review" if reasons_review else "automatic"
    steps.append({"step": "coverage_amount", "estimate_eur": amount,
                  "deductible_eur": ded.attributes["deductible_eur"] if ded else None, "eligible_eur": eligible,
                  "route": route, "review_reasons": reasons_review})
    txt = (f"Collision couverte (C-01). Le montant eligible est le devis de {amount:g} EUR moins la franchise de "
           f"{ded.attributes['deductible_eur']:g} EUR, soit {eligible:g} EUR (C-05)." if ded else
           f"Collision couverte (C-01) ; devis de {amount:g} EUR, franchise inconnue.")
    if reasons_review:
        txt += " Validation humaine requise : " + "; ".join(reasons_review) + "."
    return mk("covered", route, cite, txt, conf, eligible=eligible)


class LLMArbiter:  # pragma: no cover - optional backend, disabled by default
    """Optional LLM arbiter via LiteLLM (``VERICLAIM_LLM_MODEL``). Receives only the store
    contract JSON. Its output goes through the same schema + citation validation; on
    repeated failure the orchestrator falls back to :class:`RuleArbiter`."""
    name = "llm-arbiter"

    def __init__(self, model: str | None = None):
        self.model = model or os.getenv("VERICLAIM_LLM_MODEL")

    def propose(self, store: EvidenceStore, thresholds: dict, feedback: list[str] | None = None) -> str:
        import litellm  # type: ignore
        sys_msg = ("You are an insurance claim arbiter. Use ONLY the EvidenceStore JSON. Every claim in your "
                   "explanation must cite an evidence_id present in the store or a clause id (C-xx) present as "
                   "an ev-clause-* evidence. Fraud signals are never proof. Answer with a JSON object with keys: "
                   "claim_id, decision (covered|not_covered|undetermined), route (automatic|human_review|fraud_review), "
                   "fraud_score, fraud_risk, fraud_signals, eligible_amount_eur, citations, confidence, "
                   "needs_human_review, explanation.")
        contract = store.to_contract()
        # quarantined instruction-like text never reaches the model
        contract["evidences"] = [e for e in contract["evidences"] if e["attributes"].get("kind") != "untrusted_instruction"]
        user = json.dumps(contract, ensure_ascii=False)
        if feedback:
            user += "\n\nYour previous answer was rejected: " + " | ".join(feedback)
        resp = litellm.completion(model=self.model, messages=[{"role": "system", "content": sys_msg},
                                                              {"role": "user", "content": user}], temperature=0)
        return resp["choices"][0]["message"]["content"]
