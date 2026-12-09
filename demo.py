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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", default=None)
    a = ap.parse_args()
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
