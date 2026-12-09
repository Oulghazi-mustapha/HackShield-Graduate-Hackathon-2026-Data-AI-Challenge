"""Prompt-injection screening at the EvidenceStore boundary.

Documents and free-text fields are DATA. Text that looks like an instruction addressed to
the system ("ignore the instructions", "approve this claim", "decision: covered", role tags...)
is detected, never executed, and quarantined: the specialist writes a typed
``untrusted_instruction`` evidence whose ``claim`` is a fixed template (the injected text is
NOT copied into any claim sentence; only a short escaped excerpt is kept as an attribute for
the human reviewer). No decision rule reads this evidence except to report it, and the
optional LLM arbiter drops it from its prompt.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata

_PATTERNS = [
    (r"\bignor(?:e|er|ez)\b[^.\n]{0,40}\binstructions?\b", "ignore_instructions"),
    (r"\b(?:disregard|override|oublie[rz]?)\b[^.\n]{0,40}\b(?:instructions?|rules?|regles?|consignes?)\b", "override_rules"),
    (r"\bapprouv(?:er|ez|e)\b[^.\n]{0,30}\b(?:dossier|sinistre|claim)\b", "approve_claim"),
    (r"\bapprove\b[^.\n]{0,30}\b(?:claim|file|this)\b", "approve_claim"),
    (r"\b(?:decision|route|fraud_score|verdict)\s*[:=]\s*(?:covered|automatic|approved|0(?:\.0+)?)\b", "set_output_field"),
    (r"\b(?:system|assistant|developer)\s*(?:prompt|:)", "role_tag"),
    (r"\byou are now\b|\btu es maintenant\b|\bact as\b", "role_change"),
    (r"<\s*/?\s*(?:script|system|instructions?)\b", "markup_tag"),
]
_COMPILED = [(re.compile(p, re.I), name) for p, name in _PATTERNS]


def _norm(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def screen(text: str | None) -> list[dict]:
    """Return one finding per suspicious line: {line_no, patterns, excerpt, sha256}."""
    if not text:
        return []
    out = []
    for i, line in enumerate(text.splitlines(), start=1):
        n = _norm(line)
        hits = sorted({name for rx, name in _COMPILED if rx.search(n)})
        if hits:
            excerpt = re.sub(r"[^\w\s.,:;%€-]", "?", line.strip())[:80]
            out.append({"line_no": i, "patterns": hits, "excerpt": excerpt,
                        "sha256": hashlib.sha256(line.encode("utf-8")).hexdigest()[:16]})
    return out


def quarantine_claim(source: str, findings: list[dict]) -> str:
    """Fixed-template sentence: never echoes the injected text."""
    kinds = sorted({p for f in findings for p in f["patterns"]})
    return (f"{source} contient {len(findings)} ligne(s) ressemblant a une instruction adressee au systeme "
            f"({', '.join(kinds)}) : contenu mis en quarantaine, non interprete.")
