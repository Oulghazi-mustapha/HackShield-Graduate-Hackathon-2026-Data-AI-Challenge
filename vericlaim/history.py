"""Duplicate-attachment detection: content hashes of documents and images + a claim history.

``HistoryAgent`` is a specialist (it reads raw attachments, only to hash them). When an
attachment's SHA-256 was already seen in ANOTHER claim, it writes a typed
``duplicate_attachment`` evidence citing the earlier claim ids. The consistency auditor turns
it into a material issue ("available history" is explicitly listed by clause C-04) and the
fraud aggregator into a cited signal. History is first-seen-wins: in production it would be
ordered by declaration date.

Enabled when the orchestrator receives a ``ClaimHistory`` (CLI ``--history``, env
``VERICLAIM_HISTORY=<path.json>`` for a persistent register). Disabled by default so that
tests and benchmarks treat each claim independently.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .agents.base import AgentResult, slug
from .models import Evidence, NormalizedClaim


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class ClaimHistory:
    def __init__(self, path: Path | str | None = None):
        self.path = Path(path) if path else None
        self.index: dict[str, list[dict]] = {}
        if self.path and self.path.exists():
            self.index = json.loads(self.path.read_text(encoding="utf-8"))

    def seen_elsewhere(self, sha: str, claim_id: str) -> list[dict]:
        return [e for e in self.index.get(sha, []) if e["claim_id"] != claim_id]

    def register(self, claim_id: str, fingerprints: list[dict]) -> None:
        for fp in fingerprints:
            entries = self.index.setdefault(fp["sha256"], [])
            if not any(e["claim_id"] == claim_id for e in entries):
                entries.append({"claim_id": claim_id, "file": fp["file"], "kind": fp["kind"]})
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.index, indent=1), encoding="utf-8")


class HistoryAgent:
    name = "history_agent"

    def __init__(self, history: ClaimHistory):
        self.history = history
        self.last_fingerprints: list[dict] = []

    def run(self, claim: NormalizedClaim) -> AgentResult:
        fps, evs = [], []
        for att in claim.attachments:
            p = Path(att.path)
            if not att.exists or not p.exists() or p.stat().st_size == 0:
                continue
            sha = sha256_file(p)
            fps.append({"file": p.name, "kind": att.kind, "sha256": sha})
            prev = self.history.seen_elsewhere(sha, claim.claim_id)
            if prev:
                src = "pdf" if att.kind == "pdf" else "image" if att.kind == "image" else "form"
                ids = sorted({e["claim_id"] for e in prev})
                evs.append(Evidence(
                    evidence_id=f"ev-dup-{slug(p.stem)}", source_type=src, source_ref=f"{p.name}#sha256:{sha[:12]}",
                    claim=(f"La piece {p.name} est identique octet pour octet (SHA-256 {sha[:12]}...) a une piece deja "
                           f"soumise dans {len(ids)} autre(s) dossier(s) : {', '.join(ids)}."),
                    confidence=1.0,
                    attributes={"kind": "duplicate_attachment", "sha256": sha, "file": p.name,
                                "attachment_kind": att.kind, "previously_seen_in": ids}, produced_by=self.name))
        self.last_fingerprints = fps
        return AgentResult(agent=self.name, status="ok", evidences=evs,
                           details={"fingerprints": fps, "n_duplicates": len(evs)})
