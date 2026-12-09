"""Classification / routing helpers (deterministic by default).

* ``classify_peril``: declared incident type code if present, else a bilingual keyword
  classifier over the free-text description. An optional zero-shot backend
  (facebook/bart-large-mnli via Transformers) is enabled with ``VERICLAIM_USE_ZEROSHOT=1``;
  if it cannot load, we fall back to keywords and say so (never silently).
* ``sniff_attachment``: content-based check that the file really is what its extension says.
"""
from __future__ import annotations

import os
import re
import unicodedata
from pathlib import Path

PERILS = ("collision", "mechanical_failure", "theft", "glass", "fire", "unknown")

_KEYWORDS: dict[str, list[str]] = {
    "mechanical_failure": ["engine failure", "breakdown", "panne", "moteur", "boite de vitesse", "gearbox",
                           "mechanical", "mecanique", "without a collision", "sans collision"],
    "theft": ["theft", "stolen", "vol ", "vole", "cambriol", "effraction"],
    "glass": ["windshield", "windscreen", "pare-brise", "pare brise", "bris de glace", "glass", "vitre"],
    "fire": ["fire", "incendie", "brule", "burnt"],
    "collision": ["collision", "impact", "choc", "accroch", "crash", "hit ", "heurt", "parking", "stationnement",
                  "rear-ended", "manoeuvre"],
}
_ORDER = ["mechanical_failure", "theft", "glass", "fire", "collision"]  # most specific first


def _norm(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()


def keyword_peril(text: str) -> tuple[str, float, list[str]]:
    t = " " + _norm(text) + " "
    for peril in _ORDER:
        hits = [k for k in _KEYWORDS[peril] if k in t]
        if hits:
            return peril, min(0.6 + 0.1 * len(hits), 0.9), hits
    return "unknown", 0.3, []


def _zero_shot(text: str) -> tuple[str, float] | None:  # pragma: no cover - optional backend
    try:
        from transformers import pipeline  # type: ignore
    except Exception:
        return None
    clf = pipeline("zero-shot-classification", model=os.getenv("VERICLAIM_ZEROSHOT_MODEL", "facebook/bart-large-mnli"))
    labels = ["collision", "mechanical failure", "theft", "glass breakage", "fire"]
    res = clf(text, candidate_labels=labels)
    mapping = dict(zip(labels, ["collision", "mechanical_failure", "theft", "glass", "fire"]))
    return mapping[res["labels"][0]], float(res["scores"][0])


def classify_peril(declared_type: str | None, description: str | None) -> dict:
    """Return {peril, confidence, method, matched}."""
    if declared_type:
        code = _norm(declared_type).strip().replace(" ", "_").replace("-", "_")
        if code in PERILS and code != "unknown":
            # cross-check the declared code against the description: disagreement is recorded
            kw, _, hits = keyword_peril(description or "")
            agree = kw in (code, "unknown")
            return {"peril": code, "confidence": 1.0 if agree else 0.75, "method": "declared_code",
                    "matched": hits, "description_agrees": agree, "description_peril": kw}
    if description:
        if os.getenv("VERICLAIM_USE_ZEROSHOT") == "1":
            zs = _zero_shot(description)
            if zs is not None:
                return {"peril": zs[0], "confidence": zs[1], "method": "zero-shot-nli", "matched": [],
                        "description_agrees": True, "description_peril": zs[0]}
        peril, conf, hits = keyword_peril(description)
        return {"peril": peril, "confidence": conf, "method": "keywords", "matched": hits,
                "description_agrees": True, "description_peril": peril}
    return {"peril": "unknown", "confidence": 0.0, "method": "none", "matched": [], "description_agrees": True,
            "description_peril": "unknown"}


ZONE_WORDS = {
    "front": ["front", "avant", "pare-chocs avant", "capot", "bumper"],
    "rear": ["rear", "arriere", "coffre", "hayon", "rear-ended"],
    "left": ["left", "gauche"],
    "right": ["right", "droit"],
    "side": ["lateral", "side", "portiere", "door", "aile", "flank"],
}


def zones_in_text(text: str | None) -> set[str]:
    if not text:
        return set()
    t = _norm(text)
    found = set()
    for zone, words in ZONE_WORDS.items():
        for w in words:
            if re.search(r"(?<![a-z])" + re.escape(w), t):
                found.add(zone)
                break
    if found & {"left", "right"}:
        found.add("side")
    return found


def sniff_attachment(path: str | Path) -> str:
    """Content sniffing: 'svg' | 'pdf' | 'png' | 'jpeg' | 'text' | 'empty' | 'binary' | 'missing'."""
    p = Path(path)
    if not p.exists():
        return "missing"
    head = p.read_bytes()[:512]
    if not head.strip():
        return "empty"
    if head.startswith(b"%PDF"):
        return "pdf"
    if head.startswith(b"\x89PNG"):
        return "png"
    if head[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if b"<svg" in head.lower():
        return "svg"
    try:
        head.decode("utf-8")
        return "text"
    except UnicodeDecodeError:
        return "binary"
