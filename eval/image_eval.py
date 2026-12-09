"""Image agent measurement on programmatic SVG variants (ground truth known by construction).

Reports: view / zone / severity accuracy on usable images, severity confusion matrix,
low_quality detection precision/recall, unreadable-file handling, per-degradation results.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval.common import GEN, RESULTS  # noqa: E402
from vericlaim.agents.image_agent import GeometricSvgBackend  # noqa: E402
from vericlaim.zones import SEVERITY_ORDER  # noqa: E402


def main() -> dict:
    d = GEN / "images"
    truths = json.loads((d / "truth.json").read_text(encoding="utf-8"))
    be = GeometricSvgBackend()
    rows = []
    for t in truths:
        f = be.analyze(d / t["file"])
        pred_q = {"ok": "ok", "low_quality": "low_quality", "extraction_failed": "unreadable"}.get(f.status, f.status)
        rows.append({**t, "pred_status": f.status, "pred_quality": pred_q, "pred_view": f.view, "pred_zone": f.zone,
                     "pred_severity": f.severity, "pred_area": f.damage_area_ratio})
    usable = [r for r in rows if r["quality"] == "ok" and r["pred_quality"] == "ok"]
    acc = lambda key: round(sum(r[f"pred_{key}"] == r[key] for r in usable) / len(usable), 4)  # noqa: E731
    damaged = [r for r in usable if r["severity"] != "none"]
    conf = {a: {b: 0 for b in SEVERITY_ORDER} for a in SEVERITY_ORDER}
    for r in usable:
        conf[r["severity"]][r["pred_severity"]] += 1
    lq_true = [r["quality"] != "ok" for r in rows]
    lq_pred = [r["pred_quality"] != "ok" for r in rows]
    tp = sum(a and b for a, b in zip(lq_true, lq_pred))
    fp = sum((not a) and b for a, b in zip(lq_true, lq_pred))
    fn = sum(a and (not b) for a, b in zip(lq_true, lq_pred))
    by_deg = defaultdict(lambda: [0, 0])
    for r in rows:
        k = r["degradation"].split(":")[0] + (":" + r["degradation"].split(":")[1] if ":" in r["degradation"] else "")
        by_deg[k][0] += r["pred_quality"] == r["quality"]
        by_deg[k][1] += 1
    zone_err = [{"file": r["file"], "truth": r["zone"], "pred": r["pred_zone"]} for r in damaged if r["pred_zone"] != r["zone"]][:5]
    sev_err = Counter((r["severity"], r["pred_severity"]) for r in usable if r["pred_severity"] != r["severity"])
    out = {
        "n_variants": len(rows), "n_usable_evaluated": len(usable), "n_damaged": len(damaged),
        "view_accuracy": acc("view"), "zone_accuracy": acc("zone"),
        "zone_accuracy_damaged_only": round(sum(r["pred_zone"] == r["zone"] for r in damaged) / len(damaged), 4),
        "severity_accuracy": acc("severity"),
        "severity_within_one_class": round(sum(abs(SEVERITY_ORDER.index(r["pred_severity"]) - SEVERITY_ORDER.index(r["severity"])) <= 1
                                               for r in usable) / len(usable), 4),
        "severity_confusion_rows_truth_cols_pred": conf,
        "low_quality_detection": {"tp": tp, "fp": fp, "fn": fn, "precision": round(tp / (tp + fp), 4) if tp + fp else None,
                                  "recall": round(tp / (tp + fn), 4) if tp + fn else None,
                                  "n_degraded_truth": sum(lq_true)},
        "quality_accuracy_by_degradation": {k: f"{a}/{b}" for k, (a, b) in sorted(by_deg.items())},
        "unreadable_files_reported_as_extraction_failed": sum(r["quality"] == "unreadable" and r["pred_status"] == "extraction_failed" for r in rows),
        "n_unreadable": sum(r["quality"] == "unreadable" for r in rows),
        "zone_error_examples": zone_err,
        "severity_error_pairs": {f"{a}->{b}": n for (a, b), n in sev_err.most_common()},
        "caveat": ("Ground truth and quality cut-offs come from the same generator grammar the agent was designed for: "
                   "these numbers measure implementation correctness on synthetic scenes, not real-photo performance."),
    }
    (RESULTS / "image_eval.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    print(json.dumps(main(), indent=1))
