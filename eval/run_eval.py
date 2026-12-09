"""VeriClaim evaluation bench (system level).

Sets
  official4     the 4 provided cases vs data/synthetic-dataset/expected-results.json (dev labels)
  demo          data/sample-claim (no labels, sanity only)
  test          generated dev pool, held-out test split (never used for tuning)
  control       generated with a shifted distribution (never used for tuning)
  perturbations 18 perturbation types applied to CLM-SYN-001 and to clean generated test claims

Outputs: results/metrics.json, results/metrics.md, results/records/*.jsonl, results/figures/*.png
Run:  python eval/generate.py && python eval/train_fraud.py && python eval/run_eval.py
"""
from __future__ import annotations

import json
import shutil
import statistics
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

import jsonschema
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval.common import FIG, GEN, RESULTS, ROOT, load_labels  # noqa: E402
from vericlaim.agents.image_agent import GeometricSvgBackend  # noqa: E402
from vericlaim.citations import validate_citations  # noqa: E402
from vericlaim.faults import (HallucinatingArbiter, MalformedArbiter, RateLimitedArbiter,  # noqa: E402
                              RateLimitedImageBackend, UnavailableImageBackend)
from vericlaim.intake import load_dataset, load_policies, load_sample_claim  # noqa: E402
from vericlaim.orchestrator import Orchestrator  # noqa: E402
from vericlaim.perturb import PERTURBATIONS, perturb  # noqa: E402
from vericlaim.zones import parse_zone_text  # noqa: E402

SCHEMA = json.loads((ROOT / "contracts" / "evidence-store.schema.json").read_text(encoding="utf-8"))
DATASET = ROOT / "data" / "synthetic-dataset"
VCPU_EUR_PER_HOUR = 0.05     # assumption: small cloud vCPU, used only to turn measured CPU time into EUR
LLM_EUR_PER_1M_TOKENS = 3.0  # assumption for the OPTIONAL LLM arbiter (disabled by default)


def pct(xs, q):
    return float(np.percentile(xs, q)) if xs else None


def summarise_run(r, lab: dict | None, orch) -> dict:
    d = r.decision
    rep = validate_citations(d, r.store, orch.clause_index)
    try:
        jsonschema.validate(r.store.to_contract(), SCHEMA)
        schema_ok = True
    except jsonschema.ValidationError:
        schema_ok = False
    rec = {"claim_id": r.claim_id, "decision": d.decision, "route": d.route, "fraud_risk": d.fraud_risk,
           "fraud_score": d.fraud_score, "eligible": d.eligible_amount_eur, "confidence": d.confidence,
           "citations": d.citations, "citations_valid": rep.valid, "citation_existing_rate": rep.existing_rate,
           "citation_supporting_rate": rep.supporting_rate, "schema_ok": schema_ok, "latency_ms": r.latency_ms,
           "agent_status": r.agent_status, "error_states": r.error_states, "regenerations": r.regenerations,
           "schema_errors": r.schema_errors, "citation_rejections": r.citation_rejections,
           "evaluable": r.store.fraud.evaluable, "signals": [s["code"] for s in r.store.fraud.signal_details],
           "tokens_if_llm": r.est_llm_tokens}
    cf = r.counterfactual
    if cf:
        rec.update({"cf_cited": cf["n_cited"], "cf_effective": cf["n_cited_effective"],
                    "cf_redundant": cf["redundant_citations"], "cf_decisive_uncited": cf["decisive_uncited"],
                    "cf_sentences": cf["what_would_change_the_decision"]})
    if lab:
        rec.update({"exp_decision": lab["decision"], "exp_route": lab["route"], "fraud_label": lab.get("fraud"),
                    "scenario": lab.get("scenario"), "required_citations": lab.get("required_citations", [])})
        tr = lab.get("truth")
        if tr:
            rec["extraction"] = extraction_check(r.store, tr)
            rec["exp_eligible"] = tr.get("eligible_amount_eur")
    return rec


def extraction_check(store, truth) -> dict:
    out = {}
    E = store.first
    inc = E("incident_date")
    out["incident_date"] = bool(inc and inc.attributes["incident_date"] == truth["incident_date"])
    pe = E("incident_type")
    out["peril"] = bool(pe and pe.attributes["peril"] == truth["peril"])
    da = E("declared_amount")
    out["declared_amount"] = bool(da and abs(da.attributes["amount_eur"] - truth["declared_amount_eur"]) < 0.01)
    est = truth.get("estimate")
    if est:
        ea, ed, ez = E("estimate_amount"), E("estimate_date"), E("estimate_zone")
        out["estimate_amount"] = bool(ea and abs(ea.attributes["amount_eur"] - est["amount_eur"]) < 0.01)
        out["estimate_date"] = bool(ed and ed.attributes["estimate_date"] == est["estimate_date"])
        out["estimate_zones"] = bool(ez and set(ez.attributes.get("zones") or []) == set(parse_zone_text(est["zone_text"])))
        out["estimate_template"] = est["template"]
    imgs = [i for i in truth.get("images", []) if i["quality"] == "ok"]
    if imgs:
        prim = imgs[0]
        cand = [e for e in store.by_kind("image_damage") if e.source_ref.split("#")[0] == prim["file"]]
        out["image_zone"] = bool(cand and cand[0].attributes.get("zone") == prim["zone"])
        out["image_severity"] = bool(cand and cand[0].attributes.get("severity") == prim["severity"])
    return out


def decision_metrics(recs: list[dict]) -> dict:
    lab = [r for r in recs if "exp_decision" in r]
    if not lab:
        return {}
    n = len(lab)
    auto_pred = [r for r in lab if r["route"] == "automatic"]
    rev_pred = [r for r in lab if r["route"] != "automatic"]
    rev_true = [r for r in lab if r["exp_route"] != "automatic"]
    fr_true = [r for r in lab if r["exp_route"] == "fraud_review"]
    req = [(c in r["citations"]) for r in lab for c in r["required_citations"]]
    elig = [r for r in lab if r["exp_decision"] == "covered" and r["decision"] == "covered" and r.get("exp_eligible") is not None]
    route_conf = {a: {b: sum(1 for r in lab if r["exp_route"] == a and r["route"] == b)
                      for b in ("automatic", "human_review", "fraud_review")} for a in ("automatic", "human_review", "fraud_review")}
    return {
        "n": n,
        "decision_accuracy": round(sum(r["decision"] == r["exp_decision"] for r in lab) / n, 4),
        "route_accuracy": round(sum(r["route"] == r["exp_route"] for r in lab) / n, 4),
        "joint_accuracy": round(sum(r["route"] == r["exp_route"] and r["decision"] == r["exp_decision"] for r in lab) / n, 4),
        "automatic_route_precision": round(sum(r["exp_route"] == "automatic" for r in auto_pred) / len(auto_pred), 4) if auto_pred else None,
        "review_route_precision": round(sum(r["exp_route"] != "automatic" for r in rev_pred) / len(rev_pred), 4) if rev_pred else None,
        "review_recall_cases_needing_human": round(sum(r["route"] != "automatic" for r in rev_true) / len(rev_true), 4) if rev_true else None,
        "fraud_review_recall": round(sum(r["route"] == "fraud_review" for r in fr_true) / len(fr_true), 4) if fr_true else None,
        "human_or_fraud_review_rate": round(len(rev_pred) / n, 4),
        "abstention_rate_undetermined": round(sum(r["decision"] == "undetermined" for r in lab) / n, 4),
        "decisions_without_valid_citation_rate": round(sum(not r["citations_valid"] for r in lab) / n, 4),
        "required_clause_citation_recall": round(sum(req) / len(req), 4) if req else None,
        "eligible_amount_exact_match": f"{sum(r['eligible'] is not None and abs(r['eligible'] - r['exp_eligible']) < 0.01 for r in elig)}/{len(elig)}",
        "route_confusion_rows_expected_cols_predicted": route_conf,
    }


def fraud_metrics(recs: list[dict]) -> dict:
    lab = [r for r in recs if r.get("fraud_label") is not None]
    unk = [r for r in recs if "fraud_label" in r and r["fraud_label"] is None]
    if not lab:
        return {}
    y = np.array([r["fraud_label"] for r in lab])
    f = np.array([r["route"] == "fraud_review" for r in lab])
    tp, fp, fn, tn = int((f & (y == 1)).sum()), int((f & (y == 0)).sum()), int((~f & (y == 1)).sum()), int((~f & (y == 0)).sum())
    p = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    fps = [{"claim_id": r["claim_id"], "scenario": r["scenario"], "score": r["fraud_score"], "signals": r["signals"]}
           for r in lab if r["fraud_label"] == 0 and r["route"] == "fraud_review"][:4]
    fns = [{"claim_id": r["claim_id"], "scenario": r["scenario"], "score": r["fraud_score"], "route": r["route"],
            "signals": r["signals"]} for r in lab if r["fraud_label"] == 1 and r["route"] != "fraud_review"][:4]
    from eval.common import TARGET_PREVALENCE, prevalence_weights
    w = prevalence_weights(list(y), TARGET_PREVALENCE)
    rate_w = sum(wi for wi, fl in zip(w, f) if fl) / sum(w)
    return {"definition": "positive = routed to fraud_review; population = claims with a defined fraud label (all routes)",
            "fraud_review_share_all_claims": round(sum(r["route"] == "fraud_review" for r in recs) / len(recs), 4),
            "fraud_review_share_at_10pct_prevalence": round(rate_w, 4),
            "n": len(lab), "n_fraud": int(y.sum()), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": round(p, 4), "recall": round(rc, 4), "f1": round(2 * p * rc / (p + rc), 4) if p + rc else 0.0,
            "fraud_risk_unknown_when_label_undefined": f"{sum(r['fraud_risk'] == 'unknown' for r in unk)}/{len(unk)}",
            "score_quantiles_honest": [round(pct([r["fraud_score"] for r in lab if r["fraud_label"] == 0], q), 3) for q in (10, 50, 90)],
            "score_quantiles_fraud": [round(pct([r["fraud_score"] for r in lab if r["fraud_label"] == 1], q), 3) for q in (10, 50, 90)],
            "false_positive_examples": fps, "false_negative_examples": fns}


def extraction_metrics(recs: list[dict]) -> dict:
    agg = defaultdict(list)
    by_tmpl = defaultdict(list)
    for r in recs:
        for k, v in (r.get("extraction") or {}).items():
            if k == "estimate_template":
                continue
            agg[k].append(v)
        ex = r.get("extraction") or {}
        if "estimate_template" in ex:
            by_tmpl[ex["estimate_template"]].append(ex["estimate_amount"] and ex["estimate_date"])
    out = {k: f"{sum(v)}/{len(v)} ({sum(v) / len(v):.1%})" for k, v in sorted(agg.items())}
    out["estimate_amount_and_date_by_template"] = {k: f"{sum(v)}/{len(v)}" for k, v in sorted(by_tmpl.items())}
    return out


def ops_metrics(recs: list[dict]) -> dict:
    lat = [r["latency_ms"] for r in recs]
    fails = defaultdict(lambda: [0, 0])
    for r in recs:
        for a, st in r["agent_status"].items():
            fails[a][0] += st not in ("ok", "skipped")
            fails[a][1] += 1
    states = Counter(s for r in recs for s in r["error_states"])
    mean_tokens = statistics.mean(r["tokens_if_llm"] for r in recs) if recs else 0
    return {"n": len(recs), "latency_ms_mean": round(statistics.mean(lat), 2), "latency_ms_p50": round(pct(lat, 50), 2),
            "latency_ms_p95": round(pct(lat, 95), 2), "latency_ms_max": round(max(lat), 2),
            "agent_non_ok_rate": {a: f"{x}/{n} ({x / n:.1%})" for a, (x, n) in sorted(fails.items())},
            "error_state_counts": dict(states),
            "citation_existing_rate": round(statistics.mean(r["citation_existing_rate"] for r in recs), 4),
            "citation_supporting_rate": round(statistics.mean(r["citation_supporting_rate"] for r in recs), 4),
            "evidence_store_schema_errors": sum(not r["schema_ok"] for r in recs),
            "regenerated_outputs": sum(r["regenerations"] for r in recs),
            "malformed_outputs_rejected": sum(r["schema_errors"] for r in recs),
            "invented_citations_rejected": sum(r["citation_rejections"] for r in recs),
            "cost_eur_per_claim_default_offline": {
                "api_cost": 0.0,
                "compute_cost": round(statistics.mean(lat) / 1000 / 3600 * VCPU_EUR_PER_HOUR, 8),
                "assumption": f"{VCPU_EUR_PER_HOUR} EUR per vCPU-hour"},
            "cost_eur_per_claim_if_llm_arbiter_enabled": {
                "est_input_tokens": round(mean_tokens), "eur": round(mean_tokens / 1e6 * LLM_EUR_PER_1M_TOKENS, 5),
                "assumption": f"{LLM_EUR_PER_1M_TOKENS} EUR per 1M tokens, tokens ~= len(EvidenceStore JSON)/4 + 400"}}


def run_generated(orch, set_name: str, split: str | None, explain: bool = False) -> list[dict]:
    recs = []
    for lab in load_labels(set_name):
        if split and lab["split"] != split:
            continue
        r = orch.run(load_sample_claim(Path(lab["dir"]), Path(lab["policies"])))
        if explain:
            orch.explain(r)
        recs.append(summarise_run(r, lab, orch))
    return recs


def counterfactual_metrics(recs: list[dict]) -> dict:
    rs = [r for r in recs if "cf_cited" in r and r["cf_cited"]]
    if not rs:
        return {}

    def rate(xs):
        c = sum(x["cf_cited"] for x in xs)
        return round(sum(x["cf_effective"] for x in xs) / c, 4) if c else None
    auto = [r for r in rs if r["route"] == "automatic"]
    rev = [r for r in rs if r["route"] != "automatic"]
    return {"n_decisions": len(rs),
            "effective_support_rate_all": rate(rs),
            "effective_support_rate_automatic": rate(auto),
            "effective_support_rate_review_routes": rate(rev),
            "decisions_with_decisive_uncited_evidence": sum(bool(r["cf_decisive_uncited"]) for r in rs),
            "decisive_uncited_kinds": dict(Counter(x.split("-")[1] if x.startswith("ev-") else "clause"
                                                   for r in rs for x in r["cf_decisive_uncited"])),
            "note": ("leave-one-out: a citation is effective if removing it alone changes (decision, route, eligible "
                     "amount, fraud risk). On review routes, removing evidence can only push further towards review, "
                     "and independent contradictions are individually redundant: a low rate there means robustness, "
                     "not unsupported citations.")}


def run_perturbations(policies_dataset: dict) -> tuple[list[dict], list[dict]]:
    tmp = Path(tempfile.mkdtemp(prefix="vericlaim-pert-"))
    bases = [("CLM-SYN-001", json.loads((DATASET / "claims.json").read_text(encoding="utf-8"))[0], DATASET, policies_dataset)]
    test_labs = [lab for lab in load_labels("dev") if lab["split"] == "test" and lab["scenario"] == "clean_covered"
                 and (lab["truth"].get("estimate") or {}).get("template") == "T1" and lab["truth"]["images"]][:5]
    for lab in test_labs:
        raw = json.loads((Path(lab["dir"]) / "claim.json").read_text(encoding="utf-8"))
        bases.append((lab["claim_id"], raw, Path(lab["dir"]), load_policies(lab["policies"])))
    recs, table = [], []
    for base_id, raw, src, pols in bases:
        for name in sorted(PERTURBATIONS):
            p = perturb(raw, src, tmp / base_id / name, name)
            if p is None:
                continue
            arb = {"hallucinate": HallucinatingArbiter(), "malformed": MalformedArbiter(),
                   "rate_limited": RateLimitedArbiter()}.get(p.arbiter_fault)
            img = {"rate_limited": RateLimitedImageBackend(GeometricSvgBackend()),
                   "unavailable": UnavailableImageBackend()}.get(p.image_fault)
            orch = Orchestrator(arbiter=arb, image_backend=img, backoff_s=0.0, parallel=False)
            r = orch.run(p.raw, base_dir=p.workdir, policies=pols)
            exp = dict(p.expected)
            if exp.pop("same_as_clean", False):
                exp.update({"decision": "covered", "route": "automatic"})
            lab = {"decision": exp["decision"], "route": exp["route"], "scenario": f"perturb:{name}", "fraud": None,
                   "required_citations": [exp["citation"]] if "citation" in exp else []}
            rec = summarise_run(r, lab, orch)
            rec.update({"perturbation": name, "family": p.family, "base": base_id})
            ok = rec["decision"] == exp["decision"] and rec["route"] == exp["route"]
            if "fraud_risk" in exp:
                ok &= rec["fraud_risk"] == exp["fraud_risk"]
            if "error_state" in exp:
                ok &= exp["error_state"] in rec["error_states"]
            ok &= rec["citations_valid"]
            rec["pass"] = bool(ok)
            recs.append(rec)
    shutil.rmtree(tmp, ignore_errors=True)
    by = defaultdict(list)
    for r in recs:
        by[r["perturbation"]].append(r)
    for name, rs in sorted(by.items()):
        table.append({"perturbation": name, "family": rs[0]["family"], "n": len(rs), "pass": sum(r["pass"] for r in rs),
                      "typical_outcome": Counter(f"{r['decision']}/{r['route']}" for r in rs).most_common(1)[0][0],
                      "states": sorted({s for r in rs for s in r["error_states"]}),
                      "regenerations": sum(r["regenerations"] for r in rs)})
    return recs, table


def main() -> None:
    t0 = time.time()
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "records").mkdir(exist_ok=True)
    FIG.mkdir(exist_ok=True)
    orch = Orchestrator(parallel=False)
    expected = {r["claim_id"]: r for r in json.loads((DATASET / "expected-results.json").read_text(encoding="utf-8"))}
    official = []
    for c in load_dataset(DATASET):
        e = expected[c.claim_id]
        r = orch.run(c)
        orch.explain(r)
        rec = summarise_run(r, {"decision": e["coverage_decision"], "route": e["route"], "scenario": "official",
                                "fraud": {"low": 0, "high": 1}.get(e["fraud_risk"]),
                                "required_citations": e["required_citations"]}, orch)
        rec["exp_fraud_risk"] = e["fraud_risk"]
        rec["fraud_risk_match"] = rec["fraud_risk"] == e["fraud_risk"]
        rec["eligible_expected"] = 1550 if c.claim_id == "CLM-SYN-001" else None
        official.append(rec)
    ex = orch.run(load_dataset(DATASET)[0])
    example = {k: v for k, v in ex.decision.model_dump(mode="json").items()}
    (RESULTS / "example-decision.json").write_text(json.dumps(example, indent=2, ensure_ascii=False), encoding="utf-8")
    demo = [summarise_run(orch.run(load_sample_claim(ROOT / "data" / "sample-claim", DATASET / "policies.json")), None, orch)]
    test = run_generated(orch, "dev", "test", explain=True)
    control = run_generated(orch, "control", None, explain=True)
    # duplicate detection on the provided cases, processed in file order with a shared history
    from vericlaim.history import ClaimHistory
    horch = Orchestrator(parallel=False, history=ClaimHistory())
    duplicates = []
    for c in load_dataset(DATASET):
        r = horch.run(c)
        duplicates.append({"claim_id": c.claim_id, "decision": r.decision.decision, "route": r.decision.route,
                           "fraud_score": r.decision.fraud_score,
                           "duplicates": [{"file": e.attributes["file"], "sha256": e.attributes["sha256"][:16],
                                           "previously_seen_in": e.attributes["previously_seen_in"]}
                                          for e in r.store.by_kind("duplicate_attachment")]})
    pert, pert_table = run_perturbations(load_policies(DATASET / "policies.json"))
    gbm = Orchestrator(parallel=False, fraud_backend="gbm") if (ROOT / "models" / "fraud_gbm.txt").exists() else None
    test_gbm = run_generated(gbm, "dev", "test") if gbm else []
    control_gbm = run_generated(gbm, "control", None) if gbm else []

    for name, recs in (("official4", official), ("demo", demo), ("test", test), ("control", control), ("perturbations", pert),
                       ("test_gbm", test_gbm), ("control_gbm", control_gbm)):
        with (RESULTS / "records" / f"{name}.jsonl").open("w", encoding="utf-8") as fh:
            for r in recs:
                fh.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")

    image = json.loads((RESULTS / "image_eval.json").read_text(encoding="utf-8")) if (RESULTS / "image_eval.json").exists() else {}
    fraud_model = json.loads((RESULTS / "fraud_model.json").read_text(encoding="utf-8")) if (RESULTS / "fraud_model.json").exists() else {}
    per_scen = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for setname, recs in (("test", test), ("control", control)):
        for r in recs:
            per_scen[setname][r["scenario"]][0] += r["route"] == r["exp_route"] and r["decision"] == r["exp_decision"]
            per_scen[setname][r["scenario"]][1] += 1
    metrics = {
        "generated_at_unix": int(time.time()),
        "protocol": {
            "official4": "4 provided cases vs expected-results.json (dev labels, visible; not used for tuning)",
            "test": "generated dev pool, held-out 20% stratified split (seed 2026/13) never used for tuning",
            "control": "generated with shifted distribution (seed 7): unseen estimate template T4, +20% prices, more subtle fraud; never used for tuning",
            "tuning": "thresholds (t_low, t_review) + GBM config chosen on the generated VAL split only",
            "perturbations": f"{len(PERTURBATIONS)} perturbation types x {len({r['base'] for r in pert})} clean bases",
            "honesty": ("Labels of generated claims are true by construction but the scenarios were written knowing the "
                        "contract rules the system applies: high agreement on rule-shaped scenarios measures internal "
                        "consistency, not generalisation. The subtle-fraud / noisy-honest scenarios, the overlapping image "
                        "severity ranges and the shifted control set are the informative parts."),
        },
        "official4": {"cases": [{k: r[k] for k in ("claim_id", "decision", "route", "fraud_risk", "fraud_score", "eligible",
                                                   "citations", "confidence", "exp_decision", "exp_route", "exp_fraud_risk")}
                                for r in official],
                      "all_match": all(r["decision"] == r["exp_decision"] and r["route"] == r["exp_route"] and r["fraud_risk_match"]
                                       and set(r["required_citations"]) <= set(r["citations"]) for r in official),
                      **decision_metrics(official)},
        "test": {"decision": decision_metrics(test), "fraud": fraud_metrics(test), "extraction": extraction_metrics(test),
                 "ops": ops_metrics(test), "per_scenario_joint_accuracy": {k: f"{a}/{b}" for k, (a, b) in sorted(per_scen["test"].items())}},
        "control": {"decision": decision_metrics(control), "fraud": fraud_metrics(control), "extraction": extraction_metrics(control),
                    "ops": ops_metrics(control), "per_scenario_joint_accuracy": {k: f"{a}/{b}" for k, (a, b) in sorted(per_scen["control"].items())}},
        "gbm_backend_end_to_end": {"test": {"decision": decision_metrics(test_gbm), "fraud": fraud_metrics(test_gbm)},
                                   "control": {"decision": decision_metrics(control_gbm), "fraud": fraud_metrics(control_gbm)}} if gbm else None,
        "perturbations": {"n_runs": len(pert), "pass_rate": round(sum(r["pass"] for r in pert) / len(pert), 4),
                          "table": pert_table, "ops": ops_metrics(pert),
                          "failures": [{k: r[k] for k in ("claim_id", "perturbation", "decision", "route", "error_states")}
                                       for r in pert if not r["pass"]][:10]},
        "counterfactual": {"official4": counterfactual_metrics(official), "test": counterfactual_metrics(test),
                           "control": counterfactual_metrics(control),
                           "official4_details": [{"claim_id": r["claim_id"], "route": r["route"], "cited": r["cf_cited"],
                                                  "effective": r["cf_effective"], "redundant": r["cf_redundant"],
                                                  "decisive_uncited": r["cf_decisive_uncited"],
                                                  "what_would_change": r["cf_sentences"]} for r in official]},
        "duplicate_detection_official4": duplicates,
        "demo": {k: demo[0][k] for k in ("claim_id", "decision", "route", "fraud_risk", "eligible", "citations", "error_states")},
        "image_agent": image,
        "fraud_model_comparison": {k: fraud_model.get(k) for k in ("population_sizes", "chosen_model", "thresholds",
                                                                     "model_selection_val_logloss", "feature_importance_gain")}
        | {"eval": {s: {m: {kk: v[kk] for kk in ("precision", "recall", "f1", "roc_auc", "pr_auc", "brier", "expected_cost_per_claim",
                                                  "recall_any_review", "false_review_rate_honest", "tp", "fp", "fn", "tn") if kk in v}
                         for m, v in fraud_model["eval"][s].items() if m.startswith(("rules", "gbm"))}
                    for s in ("test", "control")}} if fraud_model else None,
        "all_runs_ops": ops_metrics(official + demo + test + control + pert),
        "bench_wall_time_s": None,
    }
    metrics["bench_wall_time_s"] = round(time.time() - t0, 1)
    (RESULTS / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    write_markdown(metrics)
    figures(test, control, pert)
    print((RESULTS / "metrics.md").read_text(encoding="utf-8"))


def _row(*cells):
    return "| " + " | ".join(str(c) for c in cells) + " |"


def write_markdown(m: dict) -> None:
    L = ["# VeriClaim - resultats du banc d'evaluation", "",
         "Genere par `python eval/run_eval.py` (aucun chiffre saisi a la main).", "",
         "## 4 cas fournis", "", _row("cas", "decision", "route", "risque", "score", "eligible", "citations", "attendu"),
         _row(*["---"] * 8)]
    for c in m["official4"]["cases"]:
        L.append(_row(c["claim_id"], c["decision"], c["route"], c["fraud_risk"], c["fraud_score"], c["eligible"],
                      " ".join(c["citations"]), f"{c['exp_decision']}/{c['exp_route']}/{c['exp_fraud_risk']}"))
    L += ["", f"Tous conformes : **{m['official4']['all_match']}**", "", "## Decision et routage", "",
          _row("metrique", "test (n=%d)" % m["test"]["decision"]["n"], "controle (n=%d)" % m["control"]["decision"]["n"]),
          _row("---", "---", "---")]
    for k in ("decision_accuracy", "route_accuracy", "joint_accuracy", "automatic_route_precision", "review_route_precision",
              "review_recall_cases_needing_human", "fraud_review_recall", "human_or_fraud_review_rate",
              "abstention_rate_undetermined", "decisions_without_valid_citation_rate", "required_clause_citation_recall",
              "eligible_amount_exact_match"):
        L.append(_row(k, m["test"]["decision"][k], m["control"]["decision"][k]))
    L += ["", "## Fraude (systeme complet, positif = route fraud_review)", "", _row("metrique", "test", "controle"), _row("---", "---", "---")]
    for k in ("n", "n_fraud", "tp", "fp", "fn", "tn", "precision", "recall", "f1", "fraud_review_share_all_claims",
              "fraud_review_share_at_10pct_prevalence", "fraud_risk_unknown_when_label_undefined",
              "score_quantiles_honest", "score_quantiles_fraud"):
        L.append(_row(k, m["test"]["fraud"][k], m["control"]["fraud"][k]))
    fm = m.get("fraud_model_comparison")
    if fm:
        L += ["", "## Modele entraine (GBM) vs regles explicables (population evaluable)", "",
              f"Seuils choisis sur VAL par cout attendu : regles {fm['thresholds']['rules']}, GBM {fm['thresholds']['gbm']}.", "",
              _row("jeu", "systeme", "precision", "rappel", "F1", "ROC-AUC", "Brier", "cout EUR/dossier"), _row(*["---"] * 8)]
        for s, d in fm["eval"].items():
            for sysn, v in d.items():
                L.append(_row(s, sysn, v.get("precision"), v.get("recall"), v.get("f1"), v.get("roc_auc"), v.get("brier"),
                              v.get("expected_cost_per_claim")))
    L += ["", "## Extraction (exact match vs verite terrain)", "", _row("champ", "test", "controle"), _row("---", "---", "---")]
    for k in m["test"]["extraction"]:
        L.append(_row(k, m["test"]["extraction"][k], m["control"]["extraction"].get(k)))
    cf = m.get("counterfactual") or {}
    if cf:
        L += ["", "## Contrefactuels (ablation leave-one-out)", "", _row("metrique", "4 cas", "test", "controle"), _row("---", "---", "---", "---")]
        for k in ("effective_support_rate_all", "effective_support_rate_automatic", "effective_support_rate_review_routes",
                  "decisions_with_decisive_uncited_evidence"):
            L.append(_row(k, cf["official4"].get(k), cf["test"].get(k), cf["control"].get(k)))
        L += ["", cf["test"].get("note", "")]
    dd = m.get("duplicate_detection_official4") or []
    if dd:
        L += ["", "## Detection de doublons (4 cas fournis, ordre du fichier, historique partage)", "",
              _row("cas", "doublons", "decision"), _row("---", "---", "---")]
        for d in dd:
            L.append(_row(d["claim_id"], "; ".join(f"{x['file']} (deja vu dans {', '.join(x['previously_seen_in'])})" for x in d["duplicates"]) or "-",
                          f"{d['decision']}/{d['route']}"))
    im = m.get("image_agent") or {}
    if im:
        L += ["", "## Agent image (variantes SVG generees)", "",
              f"vue {im['view_accuracy']}, zone {im['zone_accuracy']}, gravite {im['severity_accuracy']} "
              f"(a une classe pres {im['severity_within_one_class']}), low_quality P={im['low_quality_detection']['precision']} "
              f"R={im['low_quality_detection']['recall']} sur {im['n_variants']} variantes."]
    L += ["", "## Perturbations / cas degrades", "", f"{m['perturbations']['n_runs']} executions, taux de conformite "
          f"{m['perturbations']['pass_rate']}", "", _row("perturbation", "famille", "n", "conformes", "issue typique", "etats", "regenerations"),
          _row(*["---"] * 7)]
    for t in m["perturbations"]["table"]:
        L.append(_row(t["perturbation"], t["family"], t["n"], t["pass"], t["typical_outcome"], " ".join(t["states"]), t["regenerations"]))
    o = m["all_runs_ops"]
    L += ["", "## Exploitation (toutes executions)", "",
          f"latence moyenne {o['latency_ms_mean']} ms, p50 {o['latency_ms_p50']} ms, p95 {o['latency_ms_p95']} ms, max {o['latency_ms_max']} ms ; "
          f"erreurs de schema EvidenceStore : {o['evidence_store_schema_errors']} ; sorties regenerees : {o['regenerated_outputs']} ; "
          f"citations inventees rejetees : {o['invented_citations_rejected']} ; sorties malformees rejetees : {o['malformed_outputs_rejected']}.", "",
          f"Cout par dossier (chemin par defaut hors ligne) : API {o['cost_eur_per_claim_default_offline']['api_cost']} EUR, calcul "
          f"{o['cost_eur_per_claim_default_offline']['compute_cost']} EUR ({o['cost_eur_per_claim_default_offline']['assumption']}). "
          f"Si l'arbitre LLM optionnel etait active : ~{o['cost_eur_per_claim_if_llm_arbiter_enabled']['est_input_tokens']} tokens, "
          f"~{o['cost_eur_per_claim_if_llm_arbiter_enabled']['eur']} EUR ({o['cost_eur_per_claim_if_llm_arbiter_enabled']['assumption']}).", "",
          _row("agent", "taux non-ok"), _row("---", "---")]
    for a, v in o["agent_non_ok_rate"].items():
        L.append(_row(a, v))
    L += ["", "## Honnetete statistique", "", m["protocol"]["honesty"], ""]
    (RESULTS / "metrics.md").write_text("\n".join(L), encoding="utf-8")


def figures(test, control, pert) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    routes = ["automatic", "human_review", "fraud_review"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, (name, recs) in zip(axes, (("test", test), ("controle", control))):
        mat = np.array([[sum(1 for r in recs if r["exp_route"] == a and r["route"] == b) for b in routes] for a in routes])
        ax.imshow(mat, cmap="Blues")
        for i in range(3):
            for j in range(3):
                ax.text(j, i, mat[i, j], ha="center", va="center", color="black" if mat[i, j] < mat.max() / 2 else "white")
        ax.set_xticks(range(3), routes, rotation=20)
        ax.set_yticks(range(3), routes)
        ax.set_xlabel("route predite")
        ax.set_ylabel("route attendue")
        ax.set_title(f"Matrice de confusion du routage - {name}")
    fig.tight_layout()
    fig.savefig(FIG / "route_confusion.png", dpi=130)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(6, 3.4))
    lat = [r["latency_ms"] for r in test + control]
    ax.hist(lat, bins=40, color="#2a6f97")
    ax.axvline(np.percentile(lat, 95), c="k", ls="--", lw=1, label=f"p95 = {np.percentile(lat, 95):.1f} ms")
    ax.set_xlabel("latence par dossier (ms)")
    ax.set_title("Latence de bout en bout (test + controle)")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "latency.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    main()
