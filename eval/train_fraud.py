"""Point 11bis: trained fraud model vs explainable rule baseline.

Protocol
  * population: generated claims whose fraud label is defined AND that reach the fraud step
    of the arbiter (coverage eligible + evidence complete). Elsewhere the score is never used.
  * train (60 %): fit LightGBM; Platt calibration fitted on 5-fold out-of-fold margins of train.
  * val (20 %):   choose the model configuration (log-loss) and the routing thresholds
                  (t_low, t_review) of BOTH systems by minimising expected cost.
  * test (20 %) and control (shifted distribution): reported only, never used to tune anything.

Outputs: models/fraud_gbm.txt, models/fraud_gbm_meta.json, models/thresholds.json,
         results/fraud_model.json, results/figures/*.png
"""
from __future__ import annotations

import json
import math
import sys
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import common as C  # noqa: E402
from eval.common import FIG, RESULTS, ROOT, load_labels, prevalence_weights, reroute, route_cost, run_labelled  # noqa: E402
from vericlaim.fraud import DEFAULT_THRESHOLDS  # noqa: E402
from vericlaim.orchestrator import Orchestrator  # noqa: E402

warnings.filterwarnings("ignore")
MODELS = ROOT / "models"
CONFIGS = {
    "gbm_small": dict(num_leaves=7, n_estimators=150, learning_rate=0.05, min_child_samples=10, subsample=0.9,
                      subsample_freq=1, colsample_bytree=0.9, reg_lambda=1.0),
    "gbm_large": dict(num_leaves=31, n_estimators=400, learning_rate=0.03, min_child_samples=5, subsample=0.9,
                      subsample_freq=1, colsample_bytree=0.9, reg_lambda=0.0),
}


def _lgbm(params, seed=0):
    import lightgbm as lgb
    return lgb.LGBMClassifier(random_state=seed, verbose=-1, deterministic=True, force_row_wise=True, **params)


def _metrics(y, s, flagged):
    from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
    y, s, f = np.asarray(y), np.asarray(s, dtype=float), np.asarray(flagged, dtype=bool)
    tp, fp = int(((f) & (y == 1)).sum()), int(((f) & (y == 0)).sum())
    fn, tn = int(((~f) & (y == 1)).sum()), int(((~f) & (y == 0)).sum())
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    out = {"n": int(len(y)), "n_pos": int(y.sum()), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
           "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4)}
    if 0 < y.sum() < len(y):
        out["roc_auc"] = round(float(roc_auc_score(y, s)), 4)
        out["pr_auc"] = round(float(average_precision_score(y, s)), 4)
    out["brier"] = round(float(brier_score_loss(y, np.clip(s, 0, 1))), 4)
    return out


def tune_thresholds(recs, scores, target=None, max_rate=None, c_fn=None):
    """Grid-search (t_low, t_review) minimising expected cost on VAL.

    target: re-weight to this fraud prevalence (None = raw val prevalence);
    max_rate: capacity constraint on the (re-weighted) share routed to fraud_review;
    c_fn: override of the cost of a fraud paid automatically (sensitivity analysis)."""
    ys = [r["lab"]["fraud"] for r in recs]
    w = prevalence_weights(ys, target) if target else [1.0] * len(ys)
    W = sum(w)
    old_fn = C.C_FN_AUTO
    if c_fn is not None:
        C.C_FN_AUTO = c_fn
    best, curve = None, []
    grid = [round(x, 3) for x in np.arange(0.05, 0.96, 0.025)]
    routes_cache = {}
    try:
        for t_review in grid:
            row_best = None
            for t_low in [g for g in grid if g <= t_review]:
                th = {"t_low": t_low, "t_review": t_review}
                routes = [reroute(r, th, s) for r, s in zip(recs, scores)]
                routes_cache[(t_low, t_review)] = routes
                cost = sum(wi * C.route_cost(y, rt) for wi, y, rt in zip(w, ys, routes)) / W
                rate = sum(wi for wi, rt in zip(w, routes) if rt == "fraud_review") / W
                feasible = max_rate is None or rate <= max_rate + 1e-9
                if row_best is None or cost < row_best[0] - 1e-9:
                    row_best = (cost, t_low, rate)
                if feasible and (best is None or cost < best[0] - 1e-9):
                    best = (cost, t_low, t_review, rate)
            curve.append({"t_review": t_review, "best_t_low": row_best[1], "cost": round(float(row_best[0]), 3),
                          "fraud_review_rate": round(float(row_best[2]), 4)})
    finally:
        C.C_FN_AUTO = old_fn
    return {"t_low": best[1], "t_review": best[2], "val_expected_cost": round(float(best[0]), 3),
            "val_fraud_review_rate": round(float(best[3]), 4)}, curve


def main() -> None:
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import log_loss
    from sklearn.model_selection import StratifiedKFold

    FIG.mkdir(parents=True, exist_ok=True)
    MODELS.mkdir(exist_ok=True)
    orch = Orchestrator(parallel=False, thresholds=dict(DEFAULT_THRESHOLDS), fraud_backend="rules")
    dev = run_labelled(orch, load_labels("dev"))
    ctl = run_labelled(orch, load_labels("control"))
    pop = lambda recs, split=None: [r for r in recs if r["reached_fraud_step"] and r["lab"]["fraud"] is not None  # noqa: E731
                                    and (split is None or r["lab"]["split"] == split)]
    sets = {"train": pop(dev, "train"), "val": pop(dev, "val"), "test": pop(dev, "test"), "control": pop(ctl)}
    feat_names = sorted(sets["train"][0]["features"])
    X = {k: np.array([[r["features"][f] for f in feat_names] for r in v]) for k, v in sets.items()}
    y = {k: np.array([r["lab"]["fraud"] for r in v]) for k, v in sets.items()}
    rule_s = {k: np.array([r["run"].store.fraud.score for r in v]) for k, v in sets.items()}
    print({k: (len(v), int(y[k].sum())) for k, v in sets.items()})

    # ---- model selection on val (log-loss of calibrated probabilities) -----------------
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
    candidates = {}
    for name, params in CONFIGS.items():
        oof = np.zeros(len(y["train"]))
        for tr, te in skf.split(X["train"], y["train"]):
            m = _lgbm(params).fit(X["train"][tr], y["train"][tr])
            oof[te] = m.predict(X["train"][te], raw_score=True)
        platt = LogisticRegression(C=1e6).fit(oof.reshape(-1, 1), y["train"])
        model = _lgbm(params).fit(X["train"], y["train"])
        cal = lambda Xs, m=model, p=platt: p.predict_proba(m.predict(Xs, raw_score=True).reshape(-1, 1))[:, 1]  # noqa: E731
        candidates[name] = {"model": model, "platt": platt, "cal": cal,
                            "val_logloss": float(log_loss(y["val"], cal(X["val"]), labels=[0, 1]))}
    lr = LogisticRegression(max_iter=2000, C=1.0).fit((X["train"] - X["train"].mean(0)) / (X["train"].std(0) + 1e-9), y["train"])
    mu, sd = X["train"].mean(0), X["train"].std(0) + 1e-9
    lr_cal = lambda Xs: lr.predict_proba((Xs - mu) / sd)[:, 1]  # noqa: E731
    candidates["logreg"] = {"cal": lr_cal, "val_logloss": float(log_loss(y["val"], lr_cal(X["val"]), labels=[0, 1]))}
    gbm_names = [n for n in candidates if n.startswith("gbm")]
    chosen = min(gbm_names, key=lambda n: candidates[n]["val_logloss"])
    print("val logloss:", {n: round(c["val_logloss"], 4) for n, c in candidates.items()}, "-> chosen", chosen)
    best = candidates[chosen]
    gbm_s = {k: best["cal"](X[k]) for k in sets}
    lr_s = {k: lr_cal(X[k]) for k in sets}
    # rule score Platt-calibrated on train (for a fair Brier comparison only)
    rule_platt = LogisticRegression(C=1e6).fit(rule_s["train"].reshape(-1, 1), y["train"])
    rule_cal = {k: rule_platt.predict_proba(rule_s[k].reshape(-1, 1))[:, 1] for k in sets}

    # ---- thresholds by expected cost on VAL --------------------------------------------
    # raw-prevalence tuning (previous version, kept for the record) vs operational tuning
    th_rules_raw, curve_rules_raw = tune_thresholds(sets["val"], rule_s["val"])
    th_rules, curve_rules = tune_thresholds(sets["val"], rule_s["val"], C.TARGET_PREVALENCE, C.MAX_FRAUD_REVIEW_RATE)
    th_gbm, curve_gbm = tune_thresholds(sets["val"], gbm_s["val"], C.TARGET_PREVALENCE, C.MAX_FRAUD_REVIEW_RATE)
    sensitivity = []
    for c_fn in (500, 1000, 2000, 4000):
        for tgt in (0.05, 0.10, 0.20):
            t, _ = tune_thresholds(sets["val"], rule_s["val"], tgt, C.MAX_FRAUD_REVIEW_RATE, c_fn=c_fn)
            sensitivity.append({"cost_fraud_paid_eur": c_fn, "target_prevalence": tgt, "t_low": t["t_low"],
                                "t_review": t["t_review"], "val_fraud_review_rate_weighted": t["val_fraud_review_rate"]})
    th_rules_default = {"t_low": DEFAULT_THRESHOLDS["t_low"], "t_review": DEFAULT_THRESHOLDS["t_review"]}
    print("thresholds rules", th_rules, "gbm", th_gbm)

    # ---- report on test & control (never used above) ------------------------------------
    report = {"population_sizes": {k: {"n": len(v), "n_fraud": int(y[k].sum())} for k, v in sets.items()},
              "features": feat_names, "model_selection_val_logloss": {n: round(c["val_logloss"], 4) for n, c in candidates.items()},
              "chosen_model": chosen, "chosen_params": CONFIGS[chosen],
              "thresholds": {"rules": th_rules, "gbm": th_gbm, "rules_default": th_rules_default},
              "cost_assumptions_eur": {"fraud_paid_automatically": 2000, "human_review": 60, "fraud_review": 150,
                                       "honest_customer_friction": 100, "human_catch_rate": 0.5},
              "cost_curve_val": {"rules": curve_rules, "gbm": curve_gbm, "rules_raw_prevalence": curve_rules_raw},
              "threshold_policy": {"target_prevalence": C.TARGET_PREVALENCE, "max_fraud_review_rate": C.MAX_FRAUD_REVIEW_RATE,
                                   "rules_raw_prevalence_thresholds": th_rules_raw,
                                   "val_raw_prevalence": round(float(y["val"].mean()), 4)},
              "threshold_sensitivity_rules": sensitivity, "eval": {}}
    for split in ("test", "control", "val"):
        res = {}
        for sysname, scores, th in (("rules_default_thresholds", rule_s, th_rules_default), ("rules_tuned", rule_s, th_rules),
                                    ("gbm_tuned", gbm_s, th_gbm)):
            routes = [reroute(r, th, s) for r, s in zip(sets[split], scores[split])]
            flagged = [rt == "fraud_review" for rt in routes]
            any_review = [rt != "automatic" for rt in routes]
            prob = rule_cal[split] if sysname.startswith("rules") else scores[split]
            m = _metrics(y[split], prob, flagged)
            m["score_roc_auc_raw"] = _metrics(y[split], scores[split], flagged).get("roc_auc")
            m["recall_any_review"] = round(float(np.mean([a for a, t in zip(any_review, y[split]) if t == 1])), 4)
            m["false_review_rate_honest"] = round(float(np.mean([a for a, t in zip(any_review, y[split]) if t == 0])), 4)
            m["expected_cost_per_claim"] = round(float(np.mean([route_cost(int(t), rt) for t, rt in zip(y[split], routes)])), 2)
            m["route_counts"] = {k: routes.count(k) for k in ("automatic", "human_review", "fraud_review")}
            wts = prevalence_weights(list(y[split]))
            m["fraud_review_rate_raw"] = round(float(np.mean(flagged)), 4)
            m["fraud_review_rate_at_target_prevalence"] = round(float(sum(w for w, fl in zip(wts, flagged) if fl) / sum(wts)), 4)
            m["expected_cost_at_target_prevalence"] = round(float(sum(w * route_cost(int(t), rt) for w, t, rt in zip(wts, y[split], routes)) / sum(wts)), 2)
            res[sysname] = m
        res["logreg_score_only"] = {k: v for k, v in _metrics(y[split], lr_s[split], lr_s[split] >= 0.5).items()}
        # per-scenario recall (fraud_review) for tuned systems
        per = {}
        for sysname, scores, th in (("rules_tuned", rule_s, th_rules), ("gbm_tuned", gbm_s, th_gbm)):
            d = {}
            for r, s in zip(sets[split], scores[split]):
                sc = r["lab"]["scenario"]
                d.setdefault(sc, [0, 0])
                d[sc][0] += reroute(r, th, s) == "fraud_review"
                d[sc][1] += 1
            per[sysname] = {k: f"{a}/{b}" for k, (a, b) in sorted(d.items())}
        res["fraud_review_rate_by_scenario"] = per
        # examples of errors (test/control only), tuned rules
        ex = {"false_positives": [], "false_negatives": []}
        for r, s in zip(sets[split], rule_s[split]):
            rt = reroute(r, th_rules, s)
            lab = r["lab"]
            if lab["fraud"] == 0 and rt == "fraud_review" and len(ex["false_positives"]) < 4:
                ex["false_positives"].append({"claim_id": lab["claim_id"], "scenario": lab["scenario"], "score": float(s),
                                              "signals": [x["code"] for x in r["run"].store.fraud.signal_details]})
            if lab["fraud"] == 1 and rt != "fraud_review" and len(ex["false_negatives"]) < 4:
                ex["false_negatives"].append({"claim_id": lab["claim_id"], "scenario": lab["scenario"], "score": float(s),
                                              "route": rt, "signals": [x["code"] for x in r["run"].store.fraud.signal_details]})
        res["error_examples_rules_tuned"] = ex
        report["eval"][split] = res

    # feature importance (gain)
    booster = best["model"].booster_
    gains = booster.feature_importance(importance_type="gain")
    report["feature_importance_gain"] = {f: round(float(g), 2) for f, g in sorted(zip(feat_names, gains), key=lambda t: -t[1])}

    # ---- persist model (text format) + thresholds ------------------------------------------
    booster.save_model(str(MODELS / "fraud_gbm.txt"))
    platt = best["platt"]
    (MODELS / "fraud_gbm_meta.json").write_text(json.dumps({
        "features": feat_names, "config": chosen, "params": CONFIGS[chosen],
        "platt": {"a": float(platt.coef_[0][0]), "b": float(platt.intercept_[0])},
        "trained_on": "data/generated/dev split=train (seed 2026)", "n_train": int(len(y["train"]))}, indent=2), encoding="utf-8")
    (MODELS / "thresholds.json").write_text(json.dumps({
        "rules": {**th_rules, "source": "expected-cost minimisation on generated VAL split, re-weighted to 10 % fraud prevalence, fraud-review rate <= 25 %"},
        "gbm": {**th_gbm, "source": "expected-cost minimisation on generated VAL split, re-weighted to 10 % fraud prevalence, fraud-review rate <= 25 %"}}, indent=2), encoding="utf-8")
    (RESULTS / "fraud_model.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    _figures(sets, y, rule_s, rule_cal, gbm_s, th_rules, th_gbm, curve_rules, curve_gbm, report)
    for split in ("test", "control"):
        print(split, json.dumps({k: {kk: v[kk] for kk in ("precision", "recall", "f1", "roc_auc", "brier", "expected_cost_per_claim")
                                     if kk in v} for k, v in report["eval"][split].items() if k.startswith(("rules", "gbm"))}, indent=0))


def _figures(sets, y, rule_s, rule_cal, gbm_s, th_rules, th_gbm, curve_rules, curve_gbm, report):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from sklearn.calibration import calibration_curve
    BLUE, ORANGE, GREY = "#2a6f97", "#e07a1f", "#8a8a8a"

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, split in zip(axes, ("test", "control")):
        ax.plot([0, 1], [0, 1], ls=":", c=GREY, lw=1)
        for name, s, c in (("regles (Platt)", rule_cal[split], BLUE), ("GBM (Platt)", gbm_s[split], ORANGE)):
            fx, fy = calibration_curve(y[split], s, n_bins=6, strategy="quantile")
            ax.plot(fy, fx, marker="o", c=c, label=f"{name}  Brier={report['eval'][split][('rules_tuned' if 'regles' in name else 'gbm_tuned')]['brier']:.3f}")
        ax.set_title(f"Calibration - {split}")
        ax.set_xlabel("probabilite predite")
        ax.set_ylabel("frequence observee de fraude")
        ax.legend(fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "fraud_calibration.png", dpi=130)
    plt.close(fig)

    raw = report["cost_curve_val"]["rules_raw_prevalence"]
    cap = report["threshold_policy"]["max_fraud_review_rate"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    ax = axes[0]
    ax.plot([c["t_review"] for c in curve_rules], [c["cost"] for c in curve_rules], c=BLUE, label="regles (prevalence 10 %)")
    ax.plot([c["t_review"] for c in curve_gbm], [c["cost"] for c in curve_gbm], c=ORANGE, label="GBM (prevalence 10 %)")
    ax.plot([c["t_review"] for c in raw], [c["cost"] for c in raw], c=BLUE, ls=":", label="regles (prevalence brute val)")
    ax.axvline(th_rules["t_review"], c=BLUE, ls="--", lw=1)
    ax.axvline(th_gbm["t_review"], c=ORANGE, ls="--", lw=1)
    ax.set_xlabel("seuil de revue fraude t_review")
    ax.set_ylabel("cout attendu moyen (EUR/dossier, val)")
    ax.set_title("Cout attendu (val)")
    ax.legend(frameon=False, fontsize=8)
    ax = axes[1]
    ax.plot([c["t_review"] for c in curve_rules], [c["fraud_review_rate"] for c in curve_rules], c=BLUE, label="regles")
    ax.plot([c["t_review"] for c in curve_gbm], [c["fraud_review_rate"] for c in curve_gbm], c=ORANGE, label="GBM")
    ax.axhline(cap, c="k", ls="--", lw=1, label=f"capacite max {cap:.0%}")
    ax.axvline(th_rules["t_review"], c=BLUE, ls="--", lw=1)
    ax.set_xlabel("seuil de revue fraude t_review")
    ax.set_ylabel("part envoyee en revue fraude")
    ax.set_title("Taux de revue fraude (val, prevalence 10 %)")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "fraud_cost_curve.png", dpi=130)
    plt.close(fig)

    imp = list(report["feature_importance_gain"].items())[:12][::-1]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.barh([k for k, _ in imp], [v for _, v in imp], color=ORANGE)
    ax.set_title("Importance des variables (gain LightGBM)")
    fig.tight_layout()
    fig.savefig(FIG / "fraud_feature_importance.png", dpi=130)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    for ax, (name, s, th) in zip(axes, (("score regles", rule_s["test"], th_rules), ("probabilite GBM", gbm_s["test"], th_gbm))):
        bins = np.linspace(0, 1, 21)
        ax.hist(s[y["test"] == 0], bins=bins, alpha=0.7, color=BLUE, label="honnete")
        ax.hist(s[y["test"] == 1], bins=bins, alpha=0.7, color=ORANGE, label="fraude")
        ax.axvline(th["t_review"], c="k", ls="--", lw=1, label=f"t_review={th['t_review']}")
        ax.axvline(th["t_low"], c=GREY, ls=":", lw=1, label=f"t_low={th['t_low']}")
        ax.set_title(f"Distribution - {name} (test)")
        ax.legend(fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "fraud_score_distribution.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    main()
