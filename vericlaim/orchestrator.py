"""Deterministic orchestrator (plain code, no LLM decides the control flow).

Fixed graph:  intake -> specialists (parallel) -> EvidenceStore -> consistency audit
              -> [contract RAG || fraud aggregation] -> blind arbiter (+ validation loop)
              -> letter.

Rules:
* every failure becomes a recorded state (``TraceEvent``), never an exception that kills
  the run; the graph always reaches the arbiter and produces a Decision;
* three failure families, three responses:
    - data problem (blurry/empty image, unreadable doc) -> ``low_quality``/``extraction_failed``,
      no retry, evidence marked unusable, downstream rules route to a human;
    - transient backend error (rate limit/timeout)     -> bounded retry with backoff;
    - malformed / invalid-citation output              -> reject, log, regenerate with feedback,
      then deterministic fallback;
* the arbiter receives only the validated EvidenceStore object.
"""
from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from . import consistency, fraud
from .agents import DocumentAgent, FormAgent, ImageAgent, PolicyAgent
from .agents.base import STATUS_TO_ERROR, AgentResult, TransientAgentError
from .arbiter import RuleArbiter
from .citations import validate_citations
from .intake import IntakeError, normalize_claim
from .letter import draft_letter
from .models import Decision, ErrorState, Evidence, EvidenceStore, NormalizedClaim, TraceEvent
from .rag import ContractIndex, retrieve_into_store

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTRACT = ROOT / "data" / "synthetic-dataset" / "contracts" / "auto-policy-synthetic.md"


@dataclass
class RunResult:
    claim_id: str
    store: EvidenceStore
    decision: Decision
    trace: list[TraceEvent]
    letter: str
    agent_status: dict[str, str]
    latency_ms: float
    arbiter_attempts: int
    regenerations: int
    schema_errors: int
    citation_rejections: int
    retrieval_log: list[dict] = field(default_factory=list)
    est_llm_tokens: int = 0
    counterfactual: dict | None = None

    @property
    def error_states(self) -> list[str]:
        seen = []
        for ev in self.trace:
            if ev.error_state and ev.error_state.value not in seen:
                seen.append(ev.error_state.value)
        for s in self.decision.error_states:
            if s.value not in seen:
                seen.append(s.value)
        return seen

    def to_dict(self) -> dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "decision": self.decision.model_dump(mode="json"),
            "evidence_store": self.store.to_contract(),
            "trace": [t.model_dump(mode="json") for t in self.trace],
            "agent_status": self.agent_status,
            "error_states": self.error_states,
            "latency_ms": round(self.latency_ms, 2),
            "arbiter_attempts": self.arbiter_attempts,
            "regenerations": self.regenerations,
            "schema_errors": self.schema_errors,
            "citation_rejections": self.citation_rejections,
            "retrieval_log": self.retrieval_log,
            "est_llm_tokens_if_enabled": self.est_llm_tokens,
            "counterfactual": self.counterfactual,
        }

    def save(self, out_dir: Path | str) -> Path:
        out = Path(out_dir) / self.claim_id
        out.mkdir(parents=True, exist_ok=True)
        (out / "evidence_store.json").write_text(json.dumps(self.store.to_contract(), indent=2, ensure_ascii=False),
                                                 encoding="utf-8")
        (out / "decision.json").write_text(json.dumps(self.decision.model_dump(mode="json"), indent=2,
                                                      ensure_ascii=False), encoding="utf-8")
        (out / "trace.json").write_text(json.dumps([t.model_dump(mode="json") for t in self.trace], indent=2,
                                                   ensure_ascii=False), encoding="utf-8")
        (out / "letter.txt").write_text(self.letter, encoding="utf-8")
        return out


class Orchestrator:
    def __init__(self, contract_path: Path | str = DEFAULT_CONTRACT, image_backend=None, arbiter=None,
                 thresholds: dict | None = None, max_retries: int = 2, max_regenerations: int = 2,
                 backoff_s: float = 0.05, parallel: bool = True, fraud_backend: str | None = None,
                 history=None):
        import os
        if history is None and os.getenv("VERICLAIM_HISTORY"):
            from .history import ClaimHistory
            history = ClaimHistory(os.getenv("VERICLAIM_HISTORY"))
        self.history = history
        self.index = ContractIndex(contract_path)
        self.clause_index = self.index.as_index()
        self.image_backend = image_backend
        self.arbiter = arbiter or RuleArbiter()
        self.fallback_arbiter = RuleArbiter()
        self.fraud_backend = fraud_backend or os.getenv("VERICLAIM_FRAUD_MODEL", "rules")
        self.gbm = None
        if self.fraud_backend == "gbm":
            from .fraud_model import GbmFraudScorer
            self.gbm = GbmFraudScorer()
        self.thresholds = thresholds or fraud.load_thresholds(method=self.fraud_backend)
        self.max_retries = max_retries
        self.max_regenerations = max_regenerations
        self.backoff_s = backoff_s
        self.parallel = parallel

    # ------------------------------------------------------------------------------
    def _specialists(self):
        agents = [FormAgent(), PolicyAgent(), DocumentAgent(), ImageAgent(self.image_backend)]
        if self.history is not None:
            from .history import HistoryAgent
            agents.append(HistoryAgent(self.history))
        return agents

    def _run_agent(self, agent, claim: NormalizedClaim) -> tuple[AgentResult, list[TraceEvent]]:
        events: list[TraceEvent] = []
        for attempt in range(1, self.max_retries + 2):
            t0 = time.perf_counter()
            try:
                res = agent.run(claim)
                dt = (time.perf_counter() - t0) * 1000
                st = {"ok": "ok", "skipped": "warning"}.get(res.status, "error")
                events.append(TraceEvent(step=agent.name, status=st, attempt=attempt, duration_ms=dt,
                                         detail="; ".join(res.issues) or res.status,
                                         error_state=STATUS_TO_ERROR.get(res.status),
                                         data={"status": res.status, "n_evidences": len(res.evidences)}))
                return res, events
            except TransientAgentError as exc:
                dt = (time.perf_counter() - t0) * 1000
                events.append(TraceEvent(step=agent.name, status="retry", attempt=attempt, duration_ms=dt,
                                         detail=f"transient error, retrying: {exc}", data={"failure_kind": "transient"}))
                time.sleep(self.backoff_s * (2 ** (attempt - 1)))
            except Exception as exc:  # programming/unknown error: never kill the run
                dt = (time.perf_counter() - t0) * 1000
                events.append(TraceEvent(step=agent.name, status="error", attempt=attempt, duration_ms=dt,
                                         detail=f"unexpected {type(exc).__name__}: {exc}",
                                         error_state=ErrorState.EXTRACTION_FAILED, data={"failure_kind": "crash"}))
                return AgentResult(agent=agent.name, status="extraction_failed", issues=[str(exc)]), events
        events.append(TraceEvent(step=agent.name, status="error", attempt=self.max_retries + 1,
                                 detail="retries exhausted: backend unavailable",
                                 error_state=ErrorState.EXTRACTION_FAILED, data={"failure_kind": "transient_exhausted"}))
        return AgentResult(agent=agent.name, status="unavailable", issues=["retries exhausted"]), events

    # ------------------------------------------------------------------------------
    def run(self, claim_or_raw: NormalizedClaim | dict, base_dir: Path | str | None = None,
            policies: dict | None = None) -> RunResult:
        t_start = time.perf_counter()
        trace: list[TraceEvent] = []

        # ---- intake / validation --------------------------------------------------
        if isinstance(claim_or_raw, NormalizedClaim):
            claim = claim_or_raw
            trace.append(TraceEvent(step="intake", status="ok" if not claim.intake_issues else "warning",
                                    detail="; ".join(claim.intake_issues) or "valid",
                                    data={"format": claim.source_format}))
        else:
            try:
                claim = normalize_claim(claim_or_raw, base_dir or ".", policies or {})
                trace.append(TraceEvent(step="intake", status="ok" if not claim.intake_issues else "warning",
                                        detail="; ".join(claim.intake_issues) or "valid",
                                        data={"format": claim.source_format}))
            except IntakeError as exc:
                return self._invalid_input(claim_or_raw, str(exc), trace, t_start)
        if any("unsupported file type" in i or "file not found" in i for i in claim.intake_issues):
            trace.append(TraceEvent(step="intake", status="warning", error_state=ErrorState.INVALID_INPUT,
                                    detail="some attachments are missing or unsupported; continuing with the rest"))

        # ---- specialists (parallel, merged in fixed order => deterministic store) ----
        store = EvidenceStore(claim_id=claim.claim_id)
        agents = self._specialists()
        if self.parallel:
            with ThreadPoolExecutor(max_workers=len(agents)) as pool:
                outs = list(pool.map(lambda a: self._run_agent(a, claim), agents))
        else:
            outs = [self._run_agent(a, claim) for a in agents]
        agent_status = {}
        for res, events in outs:
            trace.extend(events)
            agent_status[res.agent] = res.status
            for ev in res.evidences:
                try:
                    store.add(Evidence.model_validate(ev.model_dump()))
                except (ValidationError, ValueError) as exc:
                    trace.append(TraceEvent(step="evidence_store", status="rejected", detail=str(exc)[:300],
                                            error_state=ErrorState.EXTRACTION_FAILED))
        quarantined = store.by_kind("untrusted_instruction")
        if quarantined:
            trace.append(TraceEvent(step="injection_screen", status="warning",
                                    detail="instruction-like text quarantined at the EvidenceStore boundary: "
                                           + ", ".join(e.evidence_id for e in quarantined),
                                    data={"findings": [f for e in quarantined for f in e.attributes["findings"]]}))
        trace.append(TraceEvent(step="evidence_store", status="ok", detail=f"{len(store.evidences)} evidences",
                                data={"ids": [e.evidence_id for e in store.evidences]}))

        # ---- consistency, RAG, fraud ------------------------------------------------
        t0 = time.perf_counter()
        try:
            store.consistency = consistency.audit(store)
            trace.append(TraceEvent(step="consistency_audit", status="ok" if store.consistency.status == "consistent"
                                    else "warning", detail=store.consistency.status,
                                    duration_ms=(time.perf_counter() - t0) * 1000,
                                    data={"issues": store.consistency.issue_details}))
        except Exception as exc:
            trace.append(TraceEvent(step="consistency_audit", status="error", detail=repr(exc),
                                    error_state=ErrorState.EXTRACTION_FAILED))
        retrieval_log: list[dict] = []
        t0 = time.perf_counter()
        try:
            retrieval_log = retrieve_into_store(self.index, store)
            trace.append(TraceEvent(step="contract_rag", status="ok", duration_ms=(time.perf_counter() - t0) * 1000,
                                    detail="retrieved " + ", ".join(e.attributes["clause_id"] for e in store.by_kind("clause")),
                                    data={"queries": retrieval_log}))
        except Exception as exc:
            trace.append(TraceEvent(step="contract_rag", status="error", detail=repr(exc),
                                    error_state=ErrorState.EXTRACTION_FAILED))
        t0 = time.perf_counter()
        try:
            store.fraud = fraud.aggregate(store)
            if self.gbm is not None:
                self.gbm.apply(store)
            trace.append(TraceEvent(step="fraud_aggregator", status="ok", duration_ms=(time.perf_counter() - t0) * 1000,
                                    detail=f"score={store.fraud.score} evaluable={store.fraud.evaluable}",
                                    data={"signals": store.fraud.signal_details}))
        except Exception as exc:
            trace.append(TraceEvent(step="fraud_aggregator", status="error", detail=repr(exc),
                                    error_state=ErrorState.EXTRACTION_FAILED))

        decision, attempts, regen, schema_err, cit_rej = self._arbitrate(store, trace)
        hist_agent = next((a for a in agents if a.name == "history_agent"), None)
        if hist_agent is not None:  # register AFTER deciding: a claim never matches itself
            self.history.register(claim.claim_id, hist_agent.last_fingerprints)
            trace.append(TraceEvent(step="history_register", status="ok",
                                    detail=f"{len(hist_agent.last_fingerprints)} fingerprints registered"))
        try:
            letter = draft_letter(decision, store)
        except Exception as exc:  # pragma: no cover
            letter = f"(lettre indisponible: {exc})"
        latency = (time.perf_counter() - t_start) * 1000
        trace.append(TraceEvent(step="done", status="ok", duration_ms=latency,
                                detail=f"{decision.decision}/{decision.route}"))
        est_tokens = len(json.dumps(store.to_contract())) // 4 + 400
        return RunResult(claim.claim_id, store, decision, trace, letter, agent_status, latency, attempts, regen,
                         schema_err, cit_rej, retrieval_log, est_tokens)

    def explain(self, run: RunResult) -> dict:
        """Leave-one-out counterfactual over the run's EvidenceStore (no raw file is read)."""
        from .counterfactual import explain
        run.counterfactual = explain(run.store, run.decision, self.index, self.thresholds, self.gbm)
        return run.counterfactual

    # ------------------------------------------------------------------------------
    def _arbitrate(self, store: EvidenceStore, trace: list[TraceEvent]):
        feedback: list[str] = []
        schema_errors = citation_rejections = 0
        attempts = 0
        arbiters = [(self.arbiter, self.max_regenerations + 1)]
        if self.arbiter is not self.fallback_arbiter:
            arbiters.append((self.fallback_arbiter, 1))
        for arb, n in arbiters:
            transient = 0
            k = 0
            while k < n:
                k += 1
                attempts += 1
                t0 = time.perf_counter()
                name = getattr(arb, "name", type(arb).__name__)
                try:
                    raw = arb.propose(store, self.thresholds, feedback)
                except TransientAgentError as exc:
                    trace.append(TraceEvent(step="arbiter", status="retry", attempt=attempts, detail=str(exc),
                                            data={"failure_kind": "transient", "arbiter": name}))
                    transient += 1
                    if transient <= self.max_retries:
                        k -= 1  # a rate limit is not a wrong answer: do not consume a regeneration
                        time.sleep(self.backoff_s * (2 ** (transient - 1)))
                    continue
                try:
                    data = json.loads(raw) if isinstance(raw, str) else raw
                    decision = Decision.model_validate(data)
                    if decision.claim_id != store.claim_id:
                        raise ValueError(f"claim_id mismatch {decision.claim_id} != {store.claim_id}")
                except (json.JSONDecodeError, ValidationError, ValueError, TypeError) as exc:
                    schema_errors += 1
                    msg = f"malformed output rejected: {str(exc)[:200]}"
                    feedback.append(msg)
                    trace.append(TraceEvent(step="arbiter", status="rejected", attempt=attempts, detail=msg,
                                            duration_ms=(time.perf_counter() - t0) * 1000,
                                            data={"failure_kind": "malformed_output", "arbiter": name}))
                    continue
                rep = validate_citations(decision, store, self.clause_index)
                if not rep.valid:
                    citation_rejections += 1
                    feedback.append("citation_invalid: " + " | ".join(rep.violations))
                    trace.append(TraceEvent(step="citation_validator", status="rejected", attempt=attempts,
                                            error_state=ErrorState.CITATION_INVALID,
                                            detail="; ".join(rep.violations),
                                            data={"failure_kind": "citation_invalid", "arbiter": name,
                                                  "rejected_citations": decision.citations}))
                    continue
                if citation_rejections and ErrorState.CITATION_INVALID not in decision.error_states:
                    decision.error_states.append(ErrorState.CITATION_INVALID)  # keep the rejection visible
                trace.append(TraceEvent(step="citation_validator", status="ok", attempt=attempts,
                                        detail=f"{rep.n_citations} citations valid",
                                        data={"existing_rate": rep.existing_rate, "supporting_rate": rep.supporting_rate}))
                trace.append(TraceEvent(step="arbiter", status="ok", attempt=attempts,
                                        duration_ms=(time.perf_counter() - t0) * 1000,
                                        detail=f"{decision.decision}/{decision.route}", data={"arbiter": name}))
                return decision, attempts, max(0, attempts - 1), schema_errors, citation_rejections
            if arb is self.arbiter and len(arbiters) > 1:
                trace.append(TraceEvent(step="arbiter", status="warning",
                                        detail="primary arbiter exhausted; falling back to deterministic rule arbiter"))
        # Nothing valid at all: safe default, cites the only facts guaranteed to exist.
        if store.get("ev-system-arbitration-failed") is None:
            store.add(Evidence(evidence_id="ev-system-arbitration-failed", source_type="form", source_ref="orchestrator",
                               claim="Aucune sortie d'arbitrage valide n'a pu etre produite.", confidence=1.0,
                               attributes={"kind": "missing_evidence", "missing": "valid_decision"}))
        decision = Decision(claim_id=store.claim_id, decision="undetermined", route="human_review",
                            fraud_score=store.fraud.score, fraud_risk="unknown", citations=["ev-system-arbitration-failed"],
                            confidence=0.0, needs_human_review=True,
                            explanation="Arbitrage automatique impossible (sorties invalides) : revue humaine.",
                            error_states=[ErrorState.NEEDS_HUMAN_REVIEW, ErrorState.CITATION_INVALID]
                            if citation_rejections else [ErrorState.NEEDS_HUMAN_REVIEW], decided_by="safe-default")
        trace.append(TraceEvent(step="arbiter", status="error", error_state=ErrorState.NEEDS_HUMAN_REVIEW,
                                detail="no valid arbiter output; safe default to human review"))
        return decision, attempts, attempts, schema_errors, citation_rejections

    def _invalid_input(self, raw: Any, reason: str, trace: list[TraceEvent], t_start: float) -> RunResult:
        cid = raw.get("claim_id") if isinstance(raw, dict) and isinstance(raw.get("claim_id"), str) else "UNKNOWN"
        store = EvidenceStore(claim_id=cid)
        store.add(Evidence(evidence_id="ev-form-intake-invalid", source_type="form", source_ref="intake",
                           claim=f"Dossier rejete a la reception : {reason}.", confidence=1.0,
                           attributes={"kind": "intake_invalid", "reason": reason}))
        trace.append(TraceEvent(step="intake", status="error", detail=reason, error_state=ErrorState.INVALID_INPUT))
        decision = Decision(claim_id=cid, decision="undetermined", route="human_review", fraud_score=None,
                            fraud_risk="unknown", citations=["ev-form-intake-invalid"], confidence=1.0,
                            needs_human_review=True, explanation=f"Dossier invalide ({reason}) : revue humaine.",
                            error_states=[ErrorState.INVALID_INPUT, ErrorState.NEEDS_HUMAN_REVIEW],
                            decided_by="intake-guard")
        latency = (time.perf_counter() - t_start) * 1000
        return RunResult(cid, store, decision, trace, draft_letter(decision, store), {}, latency, 0, 0, 0, 0)
