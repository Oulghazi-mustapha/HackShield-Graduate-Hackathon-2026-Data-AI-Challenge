"""Common result type for specialist agents.

A specialist never raises to the orchestrator for a *data* problem: it returns an
``AgentResult`` whose ``status`` maps to an error state. Only programming errors
escape, and the orchestrator converts those to ``extraction_failed`` as well.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Literal

from ..models import ErrorState, Evidence

AgentStatus = Literal["ok", "partial", "low_quality", "extraction_failed", "skipped", "unavailable"]

STATUS_TO_ERROR = {
    "low_quality": ErrorState.LOW_QUALITY,
    "extraction_failed": ErrorState.EXTRACTION_FAILED,
    "partial": ErrorState.EXTRACTION_FAILED,
    "unavailable": ErrorState.EXTRACTION_FAILED,
}


class TransientAgentError(Exception):
    """Retryable failure (e.g. rate limit / timeout of an optional remote backend)."""


@dataclass
class AgentResult:
    agent: str
    status: AgentStatus
    evidences: list[Evidence] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)


def slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "x"
