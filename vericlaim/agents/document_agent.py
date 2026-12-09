"""Document specialist: reads repair estimates (.txt as provided, real .pdf if pypdf is
installed) and extracts amount, date, zone and reference as typed evidences."""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from ..classify import sniff_attachment
from ..models import Evidence, NormalizedClaim
from ..security import quarantine_claim, screen
from ..zones import parse_zone_text
from .base import AgentResult, slug

_AMOUNT_LABELLED = re.compile(
    r"(?:montant\s+total(?:\s+ttc)?|total\s+ttc|total\s+amount|montant\s+ttc|amount\s+due|total)\s*[:=]\s*"
    r"([0-9][0-9 .  ]*(?:[.,][0-9]{1,2})?)\s*(?:eur|euros?|€)?", re.I)
_AMOUNT_ANY = re.compile(r"([0-9][0-9 .  ]*(?:[.,][0-9]{1,2})?)\s*(?:eur|euros?|€)", re.I)
_DATE_LABELLED = re.compile(r"(?:date\s+du\s+devis|date\s+of\s+estimate|estimate\s+date|date)\s*[:=]\s*"
                            r"(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})", re.I)
_ZONE = re.compile(r"^\s*(?:zone|zones?\s+endommagees?|damaged\s+area)\s*[:=]\s*(.+)$", re.I | re.M)
_REF = re.compile(r"^\s*(?:reference|ref\.?|devis\s+n[o°])\s*[:=]\s*(\S+)", re.I | re.M)


def _to_amount(s: str) -> float | None:
    s = s.replace(" ", " ").replace(" ", " ").strip()
    if re.search(r"[.,]\d{1,2}$", s):  # decimal part
        intpart, dec = re.split(r"[.,](?=\d{1,2}$)", s)
        s = re.sub(r"[ .,]", "", intpart) + "." + dec
    else:
        s = re.sub(r"[ .,]", "", s)
    try:
        return float(s)
    except ValueError:
        return None


def _to_date(s: str) -> date | None:
    try:
        if "/" in s:
            d, m, y = s.split("/")
            return date(int(y), int(m), int(d))
        return date.fromisoformat(s)
    except ValueError:
        return None


def read_document_text(path: Path) -> tuple[str | None, str]:
    """Return (text, status) where status in ok|empty|unsupported|unreadable."""
    kind = sniff_attachment(path)
    if kind == "missing":
        return None, "missing"
    if kind == "empty":
        return None, "empty"
    if kind == "pdf":
        try:
            from pypdf import PdfReader  # optional dependency
        except ImportError:
            return None, "unsupported"
        try:
            text = "\n".join((p.extract_text() or "") for p in PdfReader(str(path)).pages)
        except Exception:  # corrupted pdf
            return None, "unreadable"
        return (text, "ok") if text.strip() else (None, "empty")
    if kind == "text":
        text = path.read_text(encoding="utf-8", errors="replace")
        return (text, "ok") if text.strip() else (None, "empty")
    return None, "unreadable"


class DocumentAgent:
    name = "document_agent"

    def run(self, claim: NormalizedClaim) -> AgentResult:
        docs = [a for a in claim.attachments if a.kind == "pdf"]
        if not docs:
            ev = Evidence(
                evidence_id="ev-form-missing-repair-estimate", source_type="form",
                source_ref=f"{claim.source_ref}#/attachments",
                claim="Aucun devis de reparation n'est joint au dossier : le montant n'est pas chiffrable.",
                confidence=1.0, attributes={"kind": "missing_evidence", "missing": "repair_estimate"},
                produced_by=self.name)
            return AgentResult(agent=self.name, status="skipped", evidences=[ev], issues=["no repair estimate"])

        evs: list[Evidence] = []
        issues: list[str] = []
        statuses = []
        for idx, att in enumerate(docs):
            p = Path(att.path)
            sfx = "" if idx == 0 else f"-{idx + 1}"
            text, st = read_document_text(p)
            if text is None:
                statuses.append("low_quality" if st == "empty" else "extraction_failed")
                issues.append(f"{p.name}: document {st}")
                evs.append(Evidence(
                    evidence_id=f"ev-pdf-{slug(p.stem)}-unreadable{sfx}", source_type="pdf", source_ref=p.name,
                    claim=f"Le document {p.name} est inexploitable ({st}).", confidence=1.0,
                    attributes={"kind": "document_quality", "quality": "unusable", "reason": st},
                    produced_by=self.name))
                continue
            found = 0
            inj = screen(text)
            if inj:
                issues.append(f"{p.name}: {len(inj)} instruction-like line(s) quarantined")
                evs.append(Evidence(
                    evidence_id=f"ev-pdf-{slug(p.stem)}-untrusted-text{sfx}", source_type="pdf",
                    source_ref=f"{p.name}#lines-{'-'.join(str(f['line_no']) for f in inj)}",
                    claim=quarantine_claim(f"Le document {p.name}", inj), confidence=1.0,
                    attributes={"kind": "untrusted_instruction", "findings": inj, "untrusted": True},
                    produced_by=self.name))
                bad_lines = {f["line_no"] for f in inj}
                text = "\n".join(ln for k, ln in enumerate(text.splitlines(), start=1) if k not in bad_lines)
            totals = {_to_amount(x.group(1)) for x in _AMOUNT_LABELLED.finditer(text)} - {None}
            if len(totals) > 1:
                evs.append(Evidence(
                    evidence_id=f"ev-pdf-estimate-amount-conflict{sfx}", source_type="pdf", source_ref=f"{p.name}#totals",
                    claim=f"Le devis contient plusieurs montants totaux differents : {sorted(totals)} EUR.", confidence=0.99,
                    attributes={"kind": "estimate_amount_conflict", "amounts_eur": sorted(totals)}, produced_by=self.name))
            m = _AMOUNT_LABELLED.search(text)
            amount, amount_conf, amount_ref = None, 0.0, ""
            if m:
                amount, amount_conf = _to_amount(m.group(1)), 0.99
                amount_ref = m.group(0).split(":")[0].strip()
            else:
                cands = [_to_amount(x) for x in _AMOUNT_ANY.findall(text)]
                cands = [c for c in cands if c is not None]
                if cands:
                    amount, amount_conf, amount_ref = max(cands), 0.6, "heuristic:max-eur-amount"
            if amount is not None:
                found += 1
                evs.append(Evidence(
                    evidence_id=f"ev-pdf-estimate-amount{sfx}", source_type="pdf",
                    source_ref=f"{p.name}#{amount_ref}",
                    claim=f"Le devis de reparation indique un montant de {amount:g} EUR TTC.",
                    confidence=amount_conf, attributes={"kind": "estimate_amount", "amount_eur": amount},
                    produced_by=self.name))
            else:
                issues.append(f"{p.name}: amount not found")
            m = _DATE_LABELLED.search(text)
            if m and _to_date(m.group(1)):
                found += 1
                d = _to_date(m.group(1))
                evs.append(Evidence(
                    evidence_id=f"ev-pdf-estimate-date{sfx}", source_type="pdf", source_ref=f"{p.name}#Date du devis",
                    claim=f"Le devis est date du {d.isoformat()}.", confidence=0.98,
                    attributes={"kind": "estimate_date", "estimate_date": d.isoformat()}, produced_by=self.name))
            else:
                issues.append(f"{p.name}: estimate date not found")
            m = _ZONE.search(text)
            if m:
                found += 1
                zone_text = m.group(1).strip()
                codes = parse_zone_text(zone_text)
                evs.append(Evidence(
                    evidence_id=f"ev-pdf-estimate-zone{sfx}", source_type="pdf", source_ref=f"{p.name}#Zone",
                    claim=f"Le devis porte sur : {zone_text}.", confidence=0.95 if codes else 0.6,
                    attributes={"kind": "estimate_zone", "text": zone_text, "zones": codes}, produced_by=self.name))
            m = _REF.search(text)
            if m:
                evs.append(Evidence(
                    evidence_id=f"ev-pdf-estimate-ref{sfx}", source_type="pdf", source_ref=f"{p.name}#Reference",
                    claim=f"Reference du devis : {m.group(1)}.", confidence=0.99,
                    attributes={"kind": "estimate_reference", "reference": m.group(1)}, produced_by=self.name))
            statuses.append("ok" if found >= 2 and amount is not None else "partial")

        if all(s == "ok" for s in statuses):
            status = "ok"
        elif any(s == "ok" or s == "partial" for s in statuses):
            status = "partial"
        elif any(s == "low_quality" for s in statuses):
            status = "low_quality"
        else:
            status = "extraction_failed"
        return AgentResult(agent=self.name, status=status, evidences=evs, issues=issues)
