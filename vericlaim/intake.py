"""Intake: receive a claim file, validate it, and normalise both upstream formats.

Two formats coexist in the starter kit:

* ``data/sample-claim/claim.json``: typed attachments ``{"type","path"}``, inline policy,
  free-text French coverage ("dommages collision"), amount under ``incident``;
* ``data/synthetic-dataset/claims.json``: string attachments, ``policy_id`` reference to
  ``policies.json``, amount at the root, coverage codes (``collision_damage``).

Both are mapped to :class:`NormalizedClaim`. Recoverable problems are recorded in
``intake_issues`` (never silently dropped); unrecoverable ones raise :class:`IntakeError`,
which the orchestrator turns into the ``invalid_input`` state.
"""
from __future__ import annotations

import json
import unicodedata
from datetime import date, datetime
from pathlib import Path
from typing import Any

from .models import Attachment, NormalizedClaim, PolicyInfo

SUPPORTED_EXT = {
    ".svg": "image", ".png": "image", ".jpg": "image", ".jpeg": "image", ".webp": "image",
    ".txt": "pdf", ".pdf": "pdf", ".md": "pdf",
    ".wav": "audio", ".mp3": "audio", ".m4a": "audio",
}

# Free-text coverage labels (FR/EN) -> normalised coverage codes.
COVERAGE_SYNONYMS = {
    "collision_damage": ["collision", "dommages collision", "dommage collision", "tous risques"],
    "theft": ["theft", "vol"],
    "glass": ["glass", "bris de glace", "vitrage"],
    "third_party_liability": ["third_party_liability", "responsabilite civile", "rc", "tiers"],
}


class IntakeError(Exception):
    """Unrecoverable intake problem -> invalid_input."""


def _strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower().strip()


def normalize_coverage(values: Any) -> tuple[list[str], list[str]]:
    """Return (codes, unknown_labels)."""
    if values is None:
        return [], []
    if isinstance(values, str):  # free text may list several guarantees: "dommages collision + vol"
        import re as _re
        values = [v for v in _re.split(r"\s*(?:\+|,|;|/|et|and)\s*", values) if v.strip()]
    codes, unknown = [], []
    for raw in values:
        label = _strip_accents(str(raw)).replace("-", "_")
        hit = None
        for code, syns in COVERAGE_SYNONYMS.items():
            if label == code or any(label == _strip_accents(s) for s in syns):
                hit = code
                break
        if hit is None:  # second chance: substring match on free text
            for code, syns in COVERAGE_SYNONYMS.items():
                if any(_strip_accents(s) in label for s in syns if len(s) > 3):
                    hit = code
                    break
        if hit:
            if hit not in codes:
                codes.append(hit)
        else:
            unknown.append(str(raw))
    return codes, unknown


def _parse_date(value: Any, field: str, issues: list[str]) -> date | None:
    if value in (None, ""):
        return None
    try:
        s = str(value)
        if "T" in s:
            return datetime.fromisoformat(s.replace("Z", "+00:00")).date()
        return date.fromisoformat(s)
    except (TypeError, ValueError):
        issues.append(f"{field}: unparseable date {value!r}")
        return None


def _parse_amount(value: Any, field: str, issues: list[str]) -> float | None:
    if value in (None, ""):
        return None
    try:
        amount = float(value)
    except (TypeError, ValueError):
        issues.append(f"{field}: non-numeric amount {value!r}")
        return None
    if amount < 0 or amount != amount:  # negative or NaN
        issues.append(f"{field}: invalid amount {value!r}")
        return None
    return amount


def load_policies(path: Path | str) -> dict[str, dict]:
    path = Path(path)
    if not path.exists():
        return {}
    return {p["policy_id"]: p for p in json.loads(path.read_text(encoding="utf-8"))}


def _policy_from(raw: dict, policies: dict[str, dict], issues: list[str]) -> PolicyInfo:
    inline = raw.get("policy") if isinstance(raw.get("policy"), dict) else None
    pid = raw.get("policy_id") or (inline or {}).get("policy_id")
    ref = policies.get(pid) if pid else None
    if ref is not None:
        codes, unknown = normalize_coverage(ref.get("coverage"))
        if unknown:
            issues.append(f"policy {pid}: unknown coverage labels {unknown}")
        return PolicyInfo(
            policy_id=pid, product=ref.get("product"),
            effective_from=_parse_date(ref.get("effective_from"), "policy.effective_from", issues),
            effective_to=_parse_date(ref.get("effective_to"), "policy.effective_to", issues),
            coverage=codes, deductible_eur=_parse_amount(ref.get("deductible_eur"), "policy.deductible_eur", issues),
            source="policies.json",
        )
    if pid and policies:
        issues.append(f"policy_id {pid} not found in policies.json; falling back to inline policy")
    if inline is not None:
        codes, unknown = normalize_coverage(inline.get("coverage"))
        if unknown:
            issues.append(f"inline policy: unknown coverage labels {unknown}")
        return PolicyInfo(
            policy_id=pid, product=inline.get("product"),
            effective_from=_parse_date(inline.get("effective_from"), "policy.effective_from", issues),
            effective_to=_parse_date(inline.get("effective_to"), "policy.effective_to", issues),
            coverage=codes, deductible_eur=_parse_amount(inline.get("deductible_eur"), "policy.deductible_eur", issues),
            source="inline",
        )
    issues.append("no policy information available")
    return PolicyInfo(policy_id=pid, source="missing")


def _attachments(raw_list: Any, base_dir: Path, issues: list[str]) -> list[Attachment]:
    out: list[Attachment] = []
    if raw_list is None:
        issues.append("no attachments field")
        return out
    if not isinstance(raw_list, list):
        issues.append("attachments is not a list")
        return out
    for i, item in enumerate(raw_list):
        if isinstance(item, str):
            path_s, declared = item, None
        elif isinstance(item, dict) and "path" in item:
            path_s, declared = str(item["path"]), item.get("type")
        else:
            issues.append(f"attachment #{i}: unsupported entry {item!r}")
            continue
        path = (base_dir / path_s).resolve()
        ext = path.suffix.lower()
        kind = SUPPORTED_EXT.get(ext, "unknown")
        if kind == "unknown":
            issues.append(f"attachment {path_s}: unsupported file type '{ext}'")
        if declared and kind != "unknown" and declared != kind:
            issues.append(f"attachment {path_s}: declared type '{declared}' but extension suggests '{kind}'")
        exists = path.exists()
        if not exists:
            issues.append(f"attachment {path_s}: file not found")
        out.append(Attachment(kind=kind, path=str(path), declared_type=declared, exists=exists))
    return out


def normalize_claim(raw: Any, base_dir: Path | str, policies: dict[str, dict] | None = None,
                    source_ref: str = "claim.json", source_format: str | None = None) -> NormalizedClaim:
    """Normalise one raw claim dict (either upstream format)."""
    if not isinstance(raw, dict):
        raise IntakeError("claim payload is not a JSON object")
    claim_id = raw.get("claim_id")
    if not claim_id or not isinstance(claim_id, str):
        raise IntakeError("missing claim_id")
    if raw.get("domain", "auto") != "auto":
        raise IntakeError(f"unsupported domain {raw.get('domain')!r}")
    base_dir = Path(base_dir)
    policies = policies or {}
    issues: list[str] = []
    incident = raw.get("incident") if isinstance(raw.get("incident"), dict) else {}
    if not incident:
        issues.append("missing incident block")

    fmt = source_format or ("sample-claim" if isinstance(raw.get("policy"), dict) else "synthetic-dataset")
    amount_raw = raw.get("estimated_amount_eur", incident.get("estimated_amount_eur"))
    claim = NormalizedClaim(
        claim_id=claim_id,
        source_format=fmt,  # type: ignore[arg-type]
        source_ref=source_ref,
        incident_date=_parse_date(incident.get("date"), "incident.date", issues),
        incident_type=incident.get("type"),
        description=incident.get("description"),
        location=incident.get("location"),
        declared_at=_parse_date(raw.get("declared_at"), "declared_at", issues),
        declared_amount_eur=_parse_amount(amount_raw, "estimated_amount_eur", issues),
        reported_by=raw.get("reported_by"),
        policy=_policy_from(raw, policies, issues),
        attachments=_attachments(raw.get("attachments"), base_dir, issues),
        intake_issues=issues,
    )
    if claim.incident_date is None:
        issues.append("incident date missing or invalid")
    if not claim.description and not claim.incident_type:
        issues.append("no incident description nor type")
    return claim


def load_sample_claim(claim_dir: Path | str, policies_path: Path | str | None = None) -> NormalizedClaim:
    claim_dir = Path(claim_dir)
    claim_path = claim_dir / "claim.json"
    try:
        raw = json.loads(claim_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise IntakeError(f"claim file not found: {claim_path}") from exc
    except json.JSONDecodeError as exc:
        raise IntakeError(f"claim file is not valid JSON: {exc}") from exc
    policies = load_policies(policies_path) if policies_path else {}
    return normalize_claim(raw, claim_dir, policies, source_ref="claim.json")


def load_dataset(dataset_dir: Path | str, claims_file: str = "claims.json",
                 policies_file: str = "policies.json") -> list[NormalizedClaim]:
    dataset_dir = Path(dataset_dir)
    raw_claims = json.loads((dataset_dir / claims_file).read_text(encoding="utf-8"))
    policies = load_policies(dataset_dir / policies_file)
    return [normalize_claim(r, dataset_dir, policies, source_ref=f"{claims_file}#{r.get('claim_id')}")
            for r in raw_claims]
