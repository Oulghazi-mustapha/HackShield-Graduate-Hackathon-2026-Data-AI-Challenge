"""Contract RAG: clause-level chunking, BM25 retrieval (+ optional dense), polarity-aware
reranking, and clause evidences written to the store as citation anchors.

Design choices for contracts (not generic text):
* chunk on ``## Clause C-xx`` headings, never by character count: the clause id is the
  citation anchor;
* a deterministic polarity tagger (covers / excludes / requires_review / amount_rule)
  with negation handling ("does not prove fraud" is not a fraud clause);
* amendments (``## Avenant ...`` that "replaces"/"supersedes" C-xx) mark the original
  clause as superseded so it can no longer be cited.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from .models import Evidence, EvidenceStore

_HEAD = re.compile(r"^##\s+(Clause\s+(C-\d{2})|Avenant\s+([A-Z]-\d{2}))\s*[-:–]?\s*(.*)$", re.M)
_STOP = set("the a an of to and or is are be when in on for from by with this that it its not le la les de des du "
            "un une et ou est sont en au aux pour par avec ce cette".split())


@dataclass
class Clause:
    clause_id: str
    title: str
    text: str
    polarity: str
    conditions: list[str] = field(default_factory=list)
    superseded_by: str | None = None


def _tok(s: str) -> list[str]:
    toks = re.findall(r"[a-z0-9_]+", s.lower().replace("-", " "))
    out = []
    for t in toks:
        if t in _STOP:
            continue
        for suf in ("ing", "ed", "es", "s"):
            if len(t) > 4 and t.endswith(suf):
                t = t[: -len(suf)]
                break
        out.append(t)
    return out


def tag_polarity(text: str) -> str:
    t = text.lower()
    t_wo_neg = re.sub(r"(does not|is not|n'est pas|ne prouve pas)[^.;]*", " ", t)  # drop negated spans
    if re.search(r"\bexclu(ded|s|e)?\b|\bexclusion\b", t_wo_neg):
        return "excludes"
    if re.search(r"requires?\b[^.]*\breview|revue\s+humaine|require a [a-z ]*review", t_wo_neg):
        return "requires_review"
    if re.search(r"deductible|franchise", t_wo_neg) and re.search(r"subtract|deduct|deduit|soustrait", t_wo_neg):
        return "amount_rule"
    if re.search(r"\bis covered\b|\bare covered\b|est couvert|sont couverts", t_wo_neg):
        return "covers"
    return "informational"


def parse_contract(md: str) -> dict[str, Clause]:
    clauses: dict[str, Clause] = {}
    heads = list(_HEAD.finditer(md))
    amendments = []
    for i, m in enumerate(heads):
        body = md[m.end(): heads[i + 1].start() if i + 1 < len(heads) else len(md)].strip()
        if m.group(2):
            cid = m.group(2)
            conds = [c.strip() for c in re.findall(r"\bwhen ([^.]+)", body, re.I)]
            clauses[cid] = Clause(cid, m.group(4).strip(), body, tag_polarity(body), conds)
        else:
            amendments.append((m.group(3), m.group(4).strip(), body))
    for aid, title, body in amendments:
        for target in re.findall(r"(?:replaces|supersedes|remplace|annule)\s+(?:clause\s+)?(C-\d{2})", body, re.I):
            if target in clauses:
                clauses[target].superseded_by = aid
                new_id = f"{target}-{aid}".replace("C-", "C-")  # informational, not citable by default
                clauses.setdefault(new_id, Clause(new_id, title, body, tag_polarity(body)))
    return clauses


class ContractIndex:
    def __init__(self, contract_path: Path | str, source_name: str | None = None):
        self.path = Path(contract_path)
        self.source_name = source_name or self.path.name
        self.clauses = parse_contract(self.path.read_text(encoding="utf-8"))
        self.citable = [c for c in self.clauses.values() if c.superseded_by is None and re.fullmatch(r"C-\d{2}", c.clause_id)]
        from rank_bm25 import BM25Okapi
        self._docs = [_tok(c.title + " " + c.text) for c in self.citable]
        self._bm25 = BM25Okapi(self._docs)
        self._dense = None
        if os.getenv("VERICLAIM_USE_DENSE") == "1":  # pragma: no cover - optional backend
            try:
                from sentence_transformers import SentenceTransformer
                self._dense = SentenceTransformer(os.getenv("VERICLAIM_DENSE_MODEL", "BAAI/bge-small-en-v1.5"))
                self._dense_emb = self._dense.encode([c.title + ". " + c.text for c in self.citable],
                                                     normalize_embeddings=True)
            except Exception:
                self._dense = None

    def as_index(self) -> dict[str, dict]:
        """Lightweight view for the citation validator (clause id -> polarity)."""
        return {c.clause_id: {"polarity": c.polarity, "title": c.title} for c in self.citable}

    def search(self, query: str, intent: str | None = None, k: int = 2) -> list[tuple[Clause, float]]:
        scores = list(self._bm25.get_scores(_tok(query)))
        if self._dense is not None:  # pragma: no cover - reciprocal-rank fusion
            q = self._dense.encode([query], normalize_embeddings=True)[0]
            dense = (self._dense_emb @ q).tolist()
            rb = {i: r for r, i in enumerate(sorted(range(len(scores)), key=lambda i: -scores[i]))}
            rd = {i: r for r, i in enumerate(sorted(range(len(dense)), key=lambda i: -dense[i]))}
            scores = [1 / (60 + rb[i]) + 1 / (60 + rd[i]) for i in range(len(scores))]
        # polarity-aware rerank: a clause whose polarity matches the query intent gets a boost
        ranked = []
        for c, s in zip(self.citable, scores):
            boost = 1.5 if intent and c.polarity == intent else 1.0
            ranked.append((c, float(s) * boost))
        ranked.sort(key=lambda x: -x[1])
        top = ranked[0][1] if ranked else 0.0
        # keep top-k hits that are positive and not negligible relative to the best hit
        return [(c, s) for c, s in ranked[:k] if s > 0 and s >= 0.25 * top]


def build_queries(store: EvidenceStore) -> list[tuple[str, str, str | None]]:
    """Deterministic queries from store facts: (query_name, text, intent)."""
    q: list[tuple[str, str, str | None]] = []
    pe = store.first("incident_type")
    peril = pe.attributes.get("peril", "unknown") if pe else "unknown"
    pretty = peril.replace("_", " ")
    q.append(("peril", f"{pretty} damage coverage policy effective dates", None))
    if peril not in ("collision", "unknown"):
        q.append(("exclusion", f"{pretty} without collision excluded", "excludes"))
    if store.by_kind("missing_evidence") or store.by_kind("image_quality") or store.by_kind("document_quality"):
        q.append(("evidence", "missing evidence of the damage description human review", "requires_review"))
    if any(i.get("severity") == "material" for i in store.consistency.issue_details):
        q.append(("fraud", "material contradictions date damage description repair estimate fraud review",
                  "requires_review"))
    q.append(("amount", "covered claim accepted deductible subtracted eligible repair amount", "amount_rule"))
    return q


def retrieve_into_store(index: ContractIndex, store: EvidenceStore, k: int = 2) -> list[dict]:
    """Run the queries and write one ``ev-clause-c-xx`` contract evidence per retrieved clause."""
    log = []
    best: dict[str, tuple[Clause, float, str]] = {}
    for name, text, intent in build_queries(store):
        hits = index.search(text, intent=intent, k=k)
        log.append({"query": name, "text": text, "hits": [(c.clause_id, round(s, 3)) for c, s in hits]})
        for c, s in hits:
            if c.clause_id not in best or s > best[c.clause_id][1]:
                best[c.clause_id] = (c, s, name)
    for cid in sorted(best):
        c, s, qname = best[cid]
        eid = "ev-clause-" + cid.lower()
        if store.get(eid) is None:
            store.add(Evidence(
                evidence_id=eid, source_type="contract", source_ref=f"{index.source_name}#{cid}",
                claim=f"{cid} ({c.title}) : {c.text}", confidence=round(min(0.99, 0.6 + 0.1 * s), 3),
                attributes={"kind": "clause", "clause_id": cid, "polarity": c.polarity, "title": c.title,
                            "retrieval_score": round(s, 4), "query": qname, "conditions": c.conditions},
                produced_by="contract_rag"))
    return log
