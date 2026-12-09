"""Optional trained fraud scorer (LightGBM + Platt calibration), same boundary as the rules.

Enabled with ``VERICLAIM_FRAUD_MODEL=gbm`` (or ``Orchestrator(fraud_backend="gbm")``).
It reads features computed from the EvidenceStore only (``fraud.extract_features``),
replaces ``fraud.score`` by a calibrated probability, and keeps the rule signals (which
cite evidence ids) as the human-readable explanation, plus the top per-claim feature
contributions (LightGBM ``pred_contrib``). The model file is LightGBM's text format and
the calibration a JSON pair (a, b): nothing is unpickled.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from .fraud import extract_features
from .models import EvidenceStore

MODELS = Path(__file__).resolve().parents[1] / "models"


class GbmFraudScorer:
    def __init__(self, model_dir: Path | str = MODELS):
        import lightgbm as lgb
        model_dir = Path(model_dir)
        self.meta = json.loads((model_dir / "fraud_gbm_meta.json").read_text(encoding="utf-8"))
        self.booster = lgb.Booster(model_file=str(model_dir / "fraud_gbm.txt"))
        self.features = self.meta["features"]
        self.a, self.b = self.meta["platt"]["a"], self.meta["platt"]["b"]

    def margin_and_contrib(self, feats: dict[str, float]):
        import numpy as np
        x = np.array([[feats[f] for f in self.features]], dtype=float)
        margin = float(self.booster.predict(x, raw_score=True)[0])
        contrib = self.booster.predict(x, pred_contrib=True)[0][:-1]
        return margin, contrib

    def proba_from_margin(self, margin: float) -> float:
        return 1.0 / (1.0 + math.exp(-(self.a * margin + self.b)))

    def apply(self, store: EvidenceStore) -> None:
        if not store.fraud.evaluable:
            # out of the training domain (no readable estimate): a model probability here would be
            # an extrapolation; keep the rule score, which the arbiter reports as 'unknown' anyway.
            store.fraud.method = "rules (gbm not applied: claim outside the model's training domain)"
            return
        feats = extract_features(store)
        margin, contrib = self.margin_and_contrib(feats)
        p = self.proba_from_margin(margin)
        top = sorted(zip(self.features, contrib), key=lambda t: -t[1])[:3]
        store.fraud.signal_details = list(store.fraud.signal_details)
        store.fraud.score = round(p, 4)
        store.fraud.method = "gbm+platt (rule signals kept as explanation)"
        store.fraud.signals = list(store.fraud.signals) + [
            f"gbm_contribution : {name}={feats[name]:.3g} (+{c:.2f} logit)" for name, c in top if c > 0]
