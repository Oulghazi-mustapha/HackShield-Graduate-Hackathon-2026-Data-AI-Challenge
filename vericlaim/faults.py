"""Fault-injection wrappers used by tests and the evaluation bench.

They simulate the three failure families that must receive *different* responses:
  * malformed output    -> reject + regenerate with schema feedback;
  * invented citation   -> reject (citation_invalid) + regenerate with violation feedback;
  * rate limit/timeout  -> bounded retry with backoff (TransientAgentError);
(the fourth, a blurry/empty image, is a data problem -> low_quality, no retry).
"""
from __future__ import annotations

from .agents.base import TransientAgentError
from .arbiter import RuleArbiter


class _Counting:
    def __init__(self, n_bad: int = 1):
        self.n_bad = n_bad
        self.calls = 0
        self.inner = RuleArbiter()
        self.name = f"{type(self).__name__}->rule-arbiter"


class HallucinatingArbiter(_Counting):
    """First ``n_bad`` proposals cite an evidence id that does not exist."""

    def propose(self, store, thresholds, feedback=None):
        self.calls += 1
        out = self.inner.propose(store, thresholds, feedback)
        if self.calls <= self.n_bad:
            out["citations"] = out["citations"] + ["ev-invented-witness-statement"]
        return out


class WrongPolarityArbiter(_Counting):
    """First proposals cite an exclusion clause to justify a 'covered' conclusion."""

    def propose(self, store, thresholds, feedback=None):
        self.calls += 1
        out = self.inner.propose(store, thresholds, feedback)
        if self.calls <= self.n_bad:
            out["citations"] = out["citations"] + ["C-02"]
        return out


class MalformedArbiter(_Counting):
    """First proposals are not valid JSON / not schema-valid."""

    def propose(self, store, thresholds, feedback=None):
        self.calls += 1
        if self.calls <= self.n_bad:
            return '{"claim_id": "' + store.claim_id + '", "decision": "maybe", "confidence": 7'  # truncated JSON
        return self.inner.propose(store, thresholds, feedback)


class RateLimitedArbiter(_Counting):
    def propose(self, store, thresholds, feedback=None):
        self.calls += 1
        if self.calls <= self.n_bad:
            raise TransientAgentError("429 rate limit (simulated)")
        return self.inner.propose(store, thresholds, feedback)


class AlwaysBrokenArbiter(_Counting):
    """Never produces a valid output: the orchestrator must fall back, not crash."""

    def propose(self, store, thresholds, feedback=None):
        self.calls += 1
        return "<html>500 internal error</html>"


class RateLimitedImageBackend:
    """Wraps an image backend; the first ``n_fail`` calls raise a transient error."""

    def __init__(self, inner, n_fail: int = 1):
        self.inner, self.n_fail, self.calls = inner, n_fail, 0
        self.name = f"rate-limited({getattr(inner, 'name', '?')})"

    def analyze(self, path):
        self.calls += 1
        if self.calls <= self.n_fail:
            raise TransientAgentError("vision backend 429 (simulated)")
        return self.inner.analyze(path)


class UnavailableImageBackend:
    """Model down for the whole run (e.g. weights missing)."""
    name = "unavailable-model"

    def analyze(self, path):
        from .agents.image_agent import ImageFinding
        return ImageFinding(status="unavailable", notes=["image model unavailable (simulated)"], backend=self.name)
