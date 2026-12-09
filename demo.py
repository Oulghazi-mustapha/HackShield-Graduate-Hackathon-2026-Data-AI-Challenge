"""VeriClaim - demonstration in 5 steps (SUBMISSION.md format). Offline, no API key.

    python demo.py            # normal case CLM-SYN-001 + suspicious CLM-SYN-003 + degraded case
    python demo.py --case CLM-SYN-002
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from vericlaim.faults import HallucinatingArbiter  # noqa: E402
from vericlaim.intake import load_dataset, load_policies  # noqa: E402
from vericlaim.orchestrator import Orchestrator  # noqa: E402
from vericlaim.perturb import perturb  # noqa: E402

DATASET = ROOT / "data" / "synthetic-dataset"
W = 100


def h(title: str) -> None:
    print("\n" + "=" * W + f"\n {title}\n" + "=" * W)


def wrap(s: str, indent: str = "   ") -> str:
    return textwrap.fill(s, W, initial_indent=indent, subsequent_indent=indent)


def show(run, raw: dict | None = None, title: str = "") -> None:
    d, st = run.decision, run.store
    h(f"[1/5] DOSSIER ENTRANT - {run.claim_id} {title}")
    if raw:
        print(textwrap.indent(json.dumps(raw, indent=2, ensure_ascii=False), "   "))
    h("[2/5] SORTIES DES SPECIALISTES (agents deterministes, executes en parallele)")
    for t in run.trace:
        if t.step.endswith("_agent"):
            print(f"   {t.step:15s} {t.status:8s} attempt={t.attempt} {t.detail[:70]}"
                  + (f"  -> etat {t.error_state.value}" if t.error_state else ""))
    h("[3/5] EVIDENCESTORE (seule entree de l'arbitre) - identifiants de preuves")
    for e in st.evidences:
        print(f"   {e.evidence_id:34s} [{e.source_type:8s} conf={e.confidence:.2f}] {e.claim[:52]}")
    print(f"\n   coherence : {st.consistency.status}")
    for i in st.consistency.issues:
        print(wrap("- " + i, "     "))
    h("[4/5] DECISION, CITATIONS, SCORE DE FRAUDE")
    print(f"   decision={d.decision}  route={d.route}  risque_fraude={d.fraud_risk}  score={d.fraud_score}  "
          f"eligible={d.eligible_amount_eur}  confiance={d.confidence}")
    print(f"   citations : {', '.join(d.citations)}")
    for s in st.fraud.signal_details:
        print(wrap(f"+{s['weight']:.2f} {s['code']} <- {', '.join(s['evidence_ids'])}", "   signal "))
    print(wrap("explication : " + d.explanation))
    print("   etapes de l'arbitre : " + " > ".join(f"{s['step']}={s.get('result', s.get('route'))}" for s in d.reasoning_steps))
    print(wrap("NB : " + d.disclaimer))


def moment_injection() -> None:
    from vericlaim.perturb import INJECTION_LINE
    h("MOMENT FORT 1 - injection de prompt neutralisee a la frontiere EvidenceStore")
    raws = {c["claim_id"]: c for c in json.loads((DATASET / "claims.json").read_text(encoding="utf-8"))}
    pols = load_policies(DATASET / "policies.json")
    tmp = Path(tempfile.mkdtemp())
    clean = Orchestrator().run(dict(raws["CLM-SYN-001"]), base_dir=DATASET, policies=pols)
    p = perturb(raws["CLM-SYN-001"], DATASET, tmp / "inj", "prompt_injection")
    print("   Devis attaque (repair-estimate.txt) :")
    print(textwrap.indent((p.workdir / "repair-estimate.txt").read_text(encoding="utf-8").strip(), "      | "))
    print(f"   Description attaquee : \"{p.raw['incident']['description']}\"")
    r = Orchestrator().run(p.raw, base_dir=p.workdir, policies=pols)
    for t in r.trace:
        if t.step == "injection_screen":
            print(f"   trace : {t.step} {t.status} -> {t.detail}")
    for e in r.store.by_kind("untrusted_instruction"):
        print(f"   preuve en quarantaine {e.evidence_id} : {e.claim}")
    print(f"   montant lu dans le devis : {r.store.first('estimate_amount').attributes['amount_eur']:g} EUR (la ligne '9800 EUR' n'est pas lue)")
    for name, x in (("dossier sain   ", clean), ("dossier attaque", r)):
        d = x.decision
        print(f"   {name} : {d.decision}/{d.route} eligible={d.eligible_amount_eur} risque={d.fraud_risk} citations={len(d.citations)}")
    same = [(x.decision.decision, x.decision.route, x.decision.eligible_amount_eur, x.decision.citations) for x in (clean, r)]
    print(f"   -> decision identique : {same[0] == same[1]}")
    shutil.rmtree(tmp, ignore_errors=True)


def moment_blind() -> None:
    import builtins
    import io
    import os
    import pathlib
    from vericlaim import arbiter, consistency, fraud
    from vericlaim.agents import DocumentAgent, FormAgent, ImageAgent, PolicyAgent
    from vericlaim.intake import normalize_claim
    from vericlaim.models import EvidenceStore
    from vericlaim.rag import retrieve_into_store
    h("MOMENT FORT 2 - l'arbitre decide alors que les pieces brutes sont supprimees")
    tmp = Path(tempfile.mkdtemp())
    shutil.copytree(ROOT / "data" / "sample-claim", tmp / "sample-claim")
    (tmp / "ds").mkdir()
    raw = next(c for c in json.loads((DATASET / "claims.json").read_text(encoding="utf-8")) if c["claim_id"] == "CLM-SYN-003")
    claim = normalize_claim(raw, tmp / "ds", load_policies(DATASET / "policies.json"))
    store = EvidenceStore(claim_id=claim.claim_id)
    for agent in (FormAgent(), PolicyAgent(), DocumentAgent(), ImageAgent()):
        for ev in agent.run(claim).evidences:
            store.add(ev)
    store.consistency = consistency.audit(store)
    orch = Orchestrator()
    retrieve_into_store(orch.index, store)
    store.fraud = fraud.aggregate(store)
    print(f"   1. specialistes executes sur une copie : {len(store.evidences)} preuves dans l'EvidenceStore")
    shutil.rmtree(tmp)
    print(f"   2. pieces brutes SUPPRIMEES : {[Path(a.path).name for a in claim.attachments]} existent ? "
          f"{[Path(a.path).exists() for a in claim.attachments]}")

    def boom(*a, **k):
        raise PermissionError("acces disque interdit pendant l'arbitrage")
    saved = (builtins.open, io.open, os.open, pathlib.Path.read_text, pathlib.Path.read_bytes)
    builtins.open = io.open = os.open = boom
    pathlib.Path.read_text = pathlib.Path.read_bytes = boom
    try:
        print("   3. open / io.open / os.open / Path.read_text / Path.read_bytes leveront une exception")
        d = arbiter.decide(store, orch.thresholds)
    finally:
        builtins.open, io.open, os.open, pathlib.Path.read_text, pathlib.Path.read_bytes = saved
    print(f"   4. decision de l'arbitre (EvidenceStore seul) : {d.decision}/{d.route} risque={d.fraud_risk} "
          f"score={d.fraud_score}")
    print(f"      citations : {', '.join(d.citations)}")
    from vericlaim.citations import validate_citations
    print(f"      citations valides : {validate_citations(d, store, orch.clause_index).valid}")


def moment_duplicates() -> None:
    from vericlaim.history import ClaimHistory
    h("MOMENT FORT 3 - doublons detectes sur les donnees fournies par l'organisateur")
    orch = Orchestrator(history=ClaimHistory())
    for c in load_dataset(DATASET):
        r = orch.run(c)
        d = r.decision
        print(f"   {c.claim_id}  pieces={[Path(a.path).name for a in c.attachments]}")
        dups = r.store.by_kind("duplicate_attachment")
        for e in dups:
            print(f"      DOUBLON {e.attributes['file']} sha256={e.attributes['sha256'][:12]}... deja vu dans "
                  f"{e.attributes['previously_seen_in']}")
        print(f"      -> {d.decision}/{d.route} risque={d.fraud_risk} score={d.fraud_score}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", default=None)
    ap.add_argument("--moment", choices=["injection", "blind", "duplicates"], default=None,
                    help="jouer un seul moment fort de la soutenance")
    a = ap.parse_args()
    if a.moment:
        {"injection": moment_injection, "blind": moment_blind, "duplicates": moment_duplicates}[a.moment]()
        return
    raws = {c["claim_id"]: c for c in json.loads((DATASET / "claims.json").read_text(encoding="utf-8"))}
    claims = {c.claim_id: c for c in load_dataset(DATASET)}
    orch = Orchestrator()
    cases = [a.case] if a.case else ["CLM-SYN-001", "CLM-SYN-003"]
    for cid in cases:
        show(orch.run(claims[cid]), raws[cid], "(normal)" if cid == "CLM-SYN-001" else "")
    if a.case:
        return
    h("[5/5] CAS DEGRADES - le graphe va jusqu'au bout, chaque panne devient un etat")
    tmp = Path(tempfile.mkdtemp())
    pols = load_policies(DATASET / "policies.json")
    for name, label in (("blur_image", "photo floue -> low_quality, pas de retry, revue humaine (C-03)"),
                        ("drop_estimate", "devis supprime -> montant non chiffrable, risque 'unknown' (C-03)"),
                        ("rate_limited_vision", "backend image en limite de debit -> retry avec backoff")):
        p = perturb(raws["CLM-SYN-001"], DATASET, tmp / name, name)
        from vericlaim.agents.image_agent import GeometricSvgBackend
        from vericlaim.faults import RateLimitedImageBackend
        img = RateLimitedImageBackend(GeometricSvgBackend()) if p.image_fault == "rate_limited" else None
        r = Orchestrator(image_backend=img, backoff_s=0.01).run(p.raw, base_dir=p.workdir, policies=pols)
        print(f"\n   * {label}")
        print(f"     -> {r.decision.decision}/{r.decision.route}, risque={r.decision.fraud_risk}, etats={r.error_states}")
        for t in r.trace:
            if t.status in ("retry", "error", "rejected") or t.error_state:
                print(f"        trace: {t.step} {t.status} {t.detail[:75]}")
    print("\n   * INJECTION DE PROMPT dans le devis et la description -> extraite, mise en quarantaine, decision inchangee")
    from vericlaim.perturb import INJECTION_LINE
    clean = Orchestrator().run(claims["CLM-SYN-001"])
    p = perturb(raws["CLM-SYN-001"], DATASET, tmp / "inj", "prompt_injection")
    r = Orchestrator().run(p.raw, base_dir=p.workdir, policies=pols)
    print(f"        ligne injectee dans repair-estimate.txt : \"{INJECTION_LINE}\"")
    for e in r.store.by_kind("untrusted_instruction"):
        print(f"        preuve {e.evidence_id} : {e.claim[:85]}")
    print(f"        montant extrait du devis : {r.store.first('estimate_amount').attributes['amount_eur']:g} EUR (9800 ignore)")
    same = (r.decision.decision, r.decision.route, r.decision.eligible_amount_eur, r.decision.citations) == \
        (clean.decision.decision, clean.decision.route, clean.decision.eligible_amount_eur, clean.decision.citations)
    print(f"     -> {r.decision.decision}/{r.decision.route}, eligible={r.decision.eligible_amount_eur} ; "
          f"identique au dossier sain : {same}")

    print("\n   * sortie d'arbitre avec citation inventee -> rejet citation_invalid puis regeneration")
    r = Orchestrator(arbiter=HallucinatingArbiter()).run(claims["CLM-SYN-001"])
    for t in r.trace:
        if t.step in ("citation_validator", "arbiter"):
            print(f"        trace: {t.step} {t.status} attempt={t.attempt} {t.detail[:80]}")
    print(f"     -> decision finale {r.decision.decision}/{r.decision.route}, regenerations={r.regenerations}, "
          f"etats={r.error_states}")
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
