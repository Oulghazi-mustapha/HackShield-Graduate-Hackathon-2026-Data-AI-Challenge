"""Typed data contracts shared by every VeriClaim component.

The EvidenceStore model is a strict superset of ``contracts/evidence-store.schema.json``:
``EvidenceStore.to_contract()`` emits exactly the fields the upstream schema knows, so
the output validates against the unmodified upstream JSON Schema (see tests).
"""
from __future__ import annotations

import re
from datetime import date
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

EVIDENCE_ID_RE = re.compile(r"^ev-[a-z0-9-]+$")
CLAUSE_ID_RE = re.compile(r"^C-\d{2}$")

SourceType = Literal["form", "image", "pdf", "audio", "contract"]


class ErrorState(str, Enum):
    """The five minimal error states required by ARCHITECTURE.md (never silent)."""

    INVALID_INPUT = "invalid_input"
    LOW_QUALITY = "low_quality"
    EXTRACTION_FAILED = "extraction_failed"
    CITATION_INVALID = "citation_invalid"
    NEEDS_HUMAN_REVIEW = "needs_human_review"


class Evidence(BaseModel):
    evidence_id: str
    source_type: SourceType
    source_ref: str
    claim: str
    confidence: float = Field(ge=0.0, le=1.0)
    attributes: dict[str, Any] = Field(default_factory=dict)
    produced_by: str = "unknown"  # agent name; internal, stripped from the contract view

    @field_validator("evidence_id")
    @classmethod
    def _check_id(cls, v: str) -> str:
        if not EVIDENCE_ID_RE.match(v):
            raise ValueError(f"evidence_id {v!r} does not match ^ev-[a-z0-9-]+$")
        return v


class FraudBlock(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    signals: list[str] = Field(default_factory=list)
    # internal enrichment (not part of the upstream contract)
    signal_details: list[dict[str, Any]] = Field(default_factory=list)
    method: str = "rules-noisy-or"
    evaluable: bool = True


class ConsistencyBlock(BaseModel):
    status: Literal["consistent", "ambiguous", "inconsistent"]
    issues: list[str] = Field(default_factory=list)
    issue_details: list[dict[str, Any]] = Field(default_factory=list)


class EvidenceStore(BaseModel):
    claim_id: str
    domain: Literal["auto"] = "auto"
    evidences: list[Evidence] = Field(default_factory=list)
    fraud: FraudBlock = Field(default_factory=lambda: FraudBlock(score=0.0, signals=[], evaluable=False))
    consistency: ConsistencyBlock = Field(default_factory=lambda: ConsistencyBlock(status="consistent"))

    # ---- write API used by specialists -------------------------------------------
    def add(self, ev: Evidence) -> Evidence:
        if self.get(ev.evidence_id) is not None:
            raise ValueError(f"duplicate evidence_id {ev.evidence_id}")
        self.evidences.append(ev)
        return ev

    # ---- read API used by the arbiter ---------------------------------------------
    def get(self, evidence_id: str) -> Evidence | None:
        for ev in self.evidences:
            if ev.evidence_id == evidence_id:
                return ev
        return None

    def ids(self) -> set[str]:
        return {e.evidence_id for e in self.evidences}

    def by_kind(self, kind: str) -> list[Evidence]:
        return [e for e in self.evidences if e.attributes.get("kind") == kind]

    def first(self, kind: str) -> Evidence | None:
        found = self.by_kind(kind)
        return found[0] if found else None

    def to_contract(self) -> dict[str, Any]:
        """Serialise to the upstream contract (only schema-known keys)."""
        return {
            "claim_id": self.claim_id,
            "domain": self.domain,
            "evidences": [
                {
                    "evidence_id": e.evidence_id,
                    "source_type": e.source_type,
                    "source_ref": e.source_ref,
                    "claim": e.claim,
                    "confidence": round(float(e.confidence), 4),
                    "attributes": _jsonable(e.attributes),
                }
                for e in self.evidences
            ],
            "fraud": {"score": round(float(self.fraud.score), 4), "signals": list(self.fraud.signals)},
            "consistency": {"status": self.consistency.status, "issues": list(self.consistency.issues)},
        }


# ---------------------------------------------------------------------------------
# Normalised claim (output of intake). Raw attachments are referenced by path only.
# ---------------------------------------------------------------------------------
class Attachment(BaseModel):
    kind: Literal["image", "pdf", "audio", "unknown"]
    path: str  # resolved absolute/relative path on disk
    declared_type: str | None = None
    exists: bool = True


class PolicyInfo(BaseModel):
    policy_id: str | None
    product: str | None = None
    effective_from: date | None = None
    effective_to: date | None = None
    coverage: list[str] = Field(default_factory=list)  # normalised codes
    deductible_eur: float | None = None
    source: Literal["policies.json", "inline", "missing"] = "missing"


class NormalizedClaim(BaseModel):
    claim_id: str
    source_format: Literal["sample-claim", "synthetic-dataset", "generated"]
    source_ref: str  # e.g. "claim.json" or "claims.json#CLM-SYN-001"
    incident_date: date | None = None
    incident_type: str | None = None  # raw declared type, may be None
    description: str | None = None
    location: str | None = None
    declared_at: date | None = None
    declared_amount_eur: float | None = None
    reported_by: str | None = None
    policy: PolicyInfo
    attachments: list[Attachment] = Field(default_factory=list)
    intake_issues: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------------
# Decision (results/example-decision.json format, enriched)
# ---------------------------------------------------------------------------------
Decision_t = Literal["covered", "not_covered", "undetermined"]
Route_t = Literal["automatic", "human_review", "fraud_review"]
FraudRisk_t = Literal["low", "medium", "high", "unknown"]


class Decision(BaseModel):
    claim_id: str
    decision: Decision_t
    route: Route_t
    fraud_score: float | None = Field(default=None, ge=0.0, le=1.0)
    fraud_risk: FraudRisk_t
    fraud_signals: list[str] = Field(default_factory=list)
    eligible_amount_eur: float | None = None
    citations: list[str]
    confidence: float = Field(ge=0.0, le=1.0)
    needs_human_review: bool
    explanation: str
    reasoning_steps: list[dict[str, Any]] = Field(default_factory=list)
    error_states: list[ErrorState] = Field(default_factory=list)
    decided_by: str = "rule-arbiter"
    disclaimer: str = (
        "Prototype de recherche sur donnees synthetiques : ceci n'est pas une decision "
        "d'assurance reelle. Un signal de fraude n'est pas une preuve de fraude (C-04)."
    )


class TraceEvent(BaseModel):
    step: str
    status: Literal["ok", "warning", "error", "retry", "rejected", "skipped"]
    detail: str = ""
    error_state: ErrorState | None = None
    duration_ms: float = 0.0
    attempt: int = 1
    data: dict[str, Any] = Field(default_factory=dict)


def _jsonable(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, date):
        return obj.isoformat()
    if isinstance(obj, Enum):
        return obj.value
    if isinstance(obj, float):
        return round(obj, 6)
    return obj
