"""Scenario-first claim generator built on the grammar of the provided synthetic pack.

For each claim we FIRST draw a scenario (with its labels: decision, route, fraud flag),
THEN fabricate coherent pieces (policy, form, repair estimate text, SVG photos) that
realise it. Labels are therefore true by construction.

Honesty note (repeated in the report): scenarios are defined with knowledge of the
contract clauses, which the system also applies. Agreement on 'mechanical' scenarios
measures internal consistency; the 'noisy_honest', 'fraud_subtle' scenarios, the
overlapping image-severity ranges and the shifted control set are where the measure
says something about robustness.
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from ..zones import COST_BANDS_EUR, ZONE_LABELS_FR
from .svg_variants import make_variant

# scenario -> (weight dev, weight control, fraud label (None = not evaluable), decision, route, citations)
SCENARIOS = {
    "clean_covered":            (0.24, 0.20, 0, "covered", "automatic", ["C-01", "C-05"]),
    "noisy_honest":             (0.10, 0.12, 0, "covered", "automatic", ["C-01", "C-05"]),
    "missing_estimate":         (0.05, 0.05, None, "undetermined", "human_review", ["C-03"]),
    "missing_photos":           (0.04, 0.04, None, "undetermined", "human_review", ["C-03"]),
    "unusable_photos":          (0.04, 0.04, None, "undetermined", "human_review", ["C-03"]),
    "mechanical_excluded":      (0.07, 0.06, 0, "not_covered", "automatic", ["C-02"]),
    "no_collision_guarantee":   (0.05, 0.04, 0, "not_covered", "automatic", ["C-01"]),
    "outside_window":           (0.04, 0.04, 0, "not_covered", "automatic", ["C-01"]),
    "other_peril":              (0.03, 0.03, 0, "undetermined", "human_review", []),
    "unregistered_policy":      (0.03, 0.03, 0, "covered", "human_review", ["C-01", "C-05"]),
    "fraud_backdated_estimate": (0.06, 0.05, 1, "undetermined", "fraud_review", ["C-04"]),
    "fraud_inflated_claim":     (0.07, 0.06, 1, "undetermined", "fraud_review", ["C-04"]),
    "fraud_zone_mismatch":      (0.05, 0.05, 1, "undetermined", "fraud_review", ["C-04"]),
    "fraud_no_visible_damage":  (0.04, 0.04, 1, "undetermined", "fraud_review", ["C-04"]),
    "fraud_subtle":             (0.09, 0.15, 1, "undetermined", "fraud_review", ["C-04"]),
}

PRODUCTS = {"auto-premium": ["collision_damage", "theft", "glass"], "auto-standard": ["collision_damage"],
            "auto-basic": ["third_party_liability"]}
FR_COVERAGE = {"collision_damage": "dommages collision", "theft": "vol", "glass": "bris de glace",
               "third_party_liability": "responsabilite civile"}
SIDE_PARTS = ["front_wing", "front_door", "rear_door", "rear_wing"]

DESCRIPTIONS = {
    "side": ["Choc lateral {flank_fr} lors d'une manoeuvre de stationnement.", "Lateral impact on the {flank} side while parking.",
             "Accrochage sur le flanc {flank_fr} dans un parking.", "Side collision with a pole, {flank} side."],
    "front": ["Front impact at low speed.", "Choc avant a faible vitesse contre un muret.", "Collision avant dans un embouteillage."],
    "rear": ["Rear-ended at a traffic light.", "Choc arriere en marche arriere sur un parking.", "Vehicle hit from behind while stopped."],
    "mechanical": ["Engine failure without a collision.", "Panne moteur sur autoroute, sans choc.", "Gearbox breakdown, no collision involved."],
    "theft": ["Vehicle stolen from a public parking.", "Vol du vehicule devant le domicile."],
    "glass": ["Windshield cracked by a stone.", "Bris de glace : pare-brise fissure par un gravillon."],
}


def _estimate_text(rng: random.Random, template: str, ref: str, zone_txt: str, amount: float, d: date) -> str:
    a_int = f"{amount:.0f}"
    a_fr = f"{amount:,.2f}".replace(",", " ").replace(".", ",")
    if template == "T1":
        return (f"DOCUMENT SYNTHETIQUE - DEVIS DE REPARATION\nReference: {ref}\nVehicule: modele fictif VC-{rng.randint(1, 99):02d}\n"
                f"Zone: {zone_txt}\nMontant total TTC: {a_int} EUR\nDate du devis: {d.isoformat()}\n")
    if template == "T2":
        return (f"DEVIS ATELIER (document synthetique)\nRef. : {ref}\nZones endommagees : {zone_txt}\n"
                f"Main d'oeuvre : {amount * 0.35:,.2f} EUR\nTotal TTC = {a_fr} EUR\nDate du devis : {d.strftime('%d/%m/%Y')}\n")
    if template == "T3":
        en = (zone_txt.replace("portiere", "door").replace("aile", "wing").replace("avant", "front").replace("arriere", "rear")
              .replace("gauche", "left").replace("droite", "right").replace("pare-chocs", "bumper").replace("capot", "hood")
              .replace("hayon", "tailgate").replace(" et ", " and "))
        return (f"SYNTHETIC REPAIR ESTIMATE\nReference: {ref}\nDamaged area: {en}\nTotal amount: {amount:.2f} EUR\n"
                f"Estimate date: {d.isoformat()}\n")
    # T4: unseen template, used only in the control set (distribution shift)
    a_de = f"{amount:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return (f"GARAGE FICTIF - ESTIMATION\nDevis no: {ref}\nZone: {zone_txt.replace('portiere', 'porte')}\n"
            f"Sous-total HT: {amount / 1.2:,.2f} EUR\nMontant TTC: {a_de} EUR\nDate: {d.strftime('%d/%m/%Y')}\n")


@dataclass
class GenConfig:
    n: int
    seed: int
    control: bool = False


def _pick(rng: random.Random, control: bool) -> str:
    names = list(SCENARIOS)
    w = [SCENARIOS[n][1 if control else 0] for n in names]
    return rng.choices(names, weights=w, k=1)[0]


def _zone_fr(view: str, side: str | None, part: str) -> str:
    if view == "side":
        return ZONE_LABELS_FR[f"{side}_{part}"]
    return ZONE_LABELS_FR[{"front": {"bumper": "front_bumper", "hood": "front_hood"},
                           "rear": {"bumper": "rear_bumper", "tailgate": "rear_tailgate"}}[view][part]]


def generate(out_dir: Path | str, cfg: GenConfig) -> list[dict]:
    rng = random.Random(cfg.seed)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    policies, labels, claims_ds = [], [], []
    price = 1.2 if cfg.control else 1.0
    prefix = "CLM-CTL" if cfg.control else "CLM-GEN"
    for i in range(cfg.n):
        scen = _pick(rng, cfg.control)
        fraud_label, exp_dec, exp_route, exp_cites = SCENARIOS[scen][2:]
        cid = f"{prefix}-{i:04d}"
        cdir = out_dir / cid
        cdir.mkdir(exist_ok=True)

        # ---- policy -------------------------------------------------------------
        product = "auto-basic" if scen == "no_collision_guarantee" else rng.choice(["auto-premium", "auto-standard"])
        if scen == "mechanical_excluded":
            product = rng.choice(list(PRODUCTS))
        eff_from = date(2025, 12, 1) + timedelta(days=rng.randint(0, 270))
        eff_to = eff_from + timedelta(days=364)
        pid = f"POL-{'CTL' if cfg.control else 'GEN'}-{i:04d}"
        deductible = rng.choice([0, 150, 300, 300, 500, 750])
        policy = {"policy_id": pid, "product": product, "effective_from": eff_from.isoformat(),
                  "effective_to": eff_to.isoformat(), "coverage": PRODUCTS[product], "deductible_eur": deductible}

        # ---- incident ------------------------------------------------------------
        early = scen == "noisy_honest" and rng.random() < 0.35 or scen == "fraud_subtle" and rng.random() < 0.4
        offset = rng.randint(1, 29) if early else rng.randint(31, 330)
        inc = eff_from + timedelta(days=offset)
        if scen == "outside_window":
            inc = rng.choice([eff_from - timedelta(days=rng.randint(5, 120)), eff_to + timedelta(days=rng.randint(5, 90))])
        peril = {"mechanical_excluded": "mechanical_failure", "other_peril": rng.choice(["theft", "glass"])}.get(scen, "collision")
        view = rng.choice(["side", "side", "side", "front", "rear"])
        side = rng.choice(["left", "left", "right"]) if view == "side" else None
        part = rng.choice(SIDE_PARTS) if view == "side" else rng.choice(["bumper", "bumper", "hood" if view == "front" else "tailgate"])
        severity = rng.choice(["minor", "moderate", "moderate", "severe"])
        if peril == "collision":
            tmpl = rng.choice(DESCRIPTIONS[view])
            descr = tmpl.format(flank=side or "", flank_fr={"left": "gauche", "right": "droit"}.get(side or "", ""))
        elif peril == "mechanical_failure":
            descr = rng.choice(DESCRIPTIONS["mechanical"])
        else:
            descr = rng.choice(DESCRIPTIONS[peril])

        # ---- estimate ------------------------------------------------------------
        lo, hi = COST_BANDS_EUR[severity]
        estimate = round(rng.uniform(lo, hi) * price / 10) * 10
        est_date = inc + timedelta(days=rng.randint(0, 7))
        zone_txt = _zone_fr(view, side, part)
        if view == "side" and rng.random() < 0.5:  # estimates often list the neighbouring panel too
            nb = SIDE_PARTS[min(SIDE_PARTS.index(part) + 1, 3)] if SIDE_PARTS.index(part) < 3 else SIDE_PARTS[2]
            zone_txt = f"{ZONE_LABELS_FR[f'{side}_{nb}']} et {zone_txt}"
        declared = round(estimate * rng.uniform(0.97, 1.08) / 10) * 10
        decl_delay = rng.randint(0, 10)
        photo_sev = severity
        img_kwargs = {}
        if scen == "noisy_honest":
            kind = rng.choice(["towing", "late", "early", "band_edge"])
            if kind == "towing":
                declared = round(estimate * rng.uniform(1.15, 1.45) / 10) * 10
            elif kind == "late":
                decl_delay = rng.randint(31, 75)
            elif kind == "band_edge":
                estimate = round(hi * rng.uniform(0.95, 1.2) * price / 10) * 10
                declared = estimate
        elif scen == "fraud_backdated_estimate":
            est_date = inc - timedelta(days=rng.randint(2, 25))
        elif scen == "fraud_inflated_claim":
            declared = round(estimate * rng.uniform(2.0, 6.0) / 10) * 10
        elif scen == "fraud_zone_mismatch":
            other = {"side": rng.choice(["front", "rear"]), "front": "rear", "rear": "front"}[view]
            zone_txt = ZONE_LABELS_FR["front_bumper" if other == "front" else "rear_bumper"]
            if view == "side" and rng.random() < 0.5:  # or the opposite flank
                zone_txt = _zone_fr("side", "right" if side == "left" else "left", part)
        elif scen == "fraud_no_visible_damage":
            photo_sev = "none"
        elif scen == "fraud_subtle":
            kind = rng.choice(["padded_estimate", "moderate_inflation", "padded_and_early", "severity_mismatch"])
            if kind == "padded_estimate":
                estimate = round(hi * rng.uniform(1.1, 1.7) / 10) * 10
                declared = estimate
            elif kind == "moderate_inflation":
                declared = round(estimate * rng.uniform(1.3, 1.95) / 10) * 10
            elif kind == "padded_and_early":
                estimate = round(hi * rng.uniform(1.0, 1.4) / 10) * 10
                declared = round(estimate * rng.uniform(1.0, 1.3) / 10) * 10
            else:  # photo shows minor damage, estimate priced as severe
                photo_sev = "minor"
                estimate = round(rng.uniform(*COST_BANDS_EUR["severe"]) / 10) * 10
                declared = estimate
        if peril == "mechanical_failure" and rng.random() < 0.5:
            zone_txt = "moteur"

        # ---- attachments ---------------------------------------------------------
        attachments: list[str] = []
        img_truth = []
        if scen != "missing_photos" and peril in ("collision", "glass", "theft") or (peril == "mechanical_failure" and rng.random() < 0.3):
            n_extra = rng.choice([0, 0, 1, 2])
            views = [view] + rng.sample([v for v in ("side", "front", "rear") if v != view], n_extra)
            for k, v in enumerate(views):
                fname = f"photo-{k + 1}.svg"
                sev = photo_sev if k == 0 else "none"
                deg = "none"
                if scen == "unusable_photos":
                    deg = rng.choice(["blur:8", "blur:12", "opacity:0.2", "noise:120", "empty"])
                elif rng.random() < 0.15:
                    deg = rng.choice(["blur:2", "blur:3", "noise:15", "opacity:0.7"])
                t = make_variant(rng, cdir / fname, v if k else view, sev,
                                 part if k == 0 else ("front_door" if v == "side" else "bumper"),
                                 mirrored=(side == "right") if v == "side" else False, degradation=deg)
                img_truth.append(t.__dict__)
                attachments.append(fname)
        est_truth = None
        if scen != "missing_estimate" and peril != "other" and not (peril in ("theft", "glass") and rng.random() < 0.3):
            template = "T4" if cfg.control else rng.choice(["T1", "T1", "T2", "T3"])
            (cdir / "repair-estimate.txt").write_text(
                _estimate_text(rng, template, f"DEV-{i:04d}", zone_txt, estimate, est_date), encoding="utf-8")
            attachments.append("repair-estimate.txt")
            est_truth = {"amount_eur": float(estimate), "estimate_date": est_date.isoformat(), "zone_text": zone_txt,
                         "template": template}

        # ---- policy register / claim format ----------------------------------------
        unregistered = scen == "unregistered_policy"
        if not unregistered:
            policies.append(policy)
        sample_format = unregistered or rng.random() < (0.45 if cfg.control else 0.3)
        declared_at = inc + timedelta(days=decl_delay)
        if sample_format:
            raw = {"claim_id": cid, "domain": "auto", "declared_at": f"{declared_at.isoformat()}T09:00:00Z",
                   "incident": {"date": inc.isoformat(), "location": "Lieu fictif", "description": descr,
                                "estimated_amount_eur": declared},
                   "policy": {"policy_id": pid if not unregistered else pid + "-X",
                              "coverage": " + ".join(FR_COVERAGE[c] for c in policy["coverage"]),
                              "deductible_eur": deductible},
                   "attachments": [{"type": "image" if a.endswith(".svg") else "pdf", "path": a} for a in attachments]}
            if peril != "collision" or rng.random() < 0.5:
                raw["incident"]["type"] = peril
        else:
            raw = {"claim_id": cid, "policy_id": pid, "incident": {"date": inc.isoformat(), "type": peril, "description": descr},
                   "estimated_amount_eur": declared, "attachments": attachments, "reported_by": "policyholder",
                   "declared_at": declared_at.isoformat()}
        (cdir / "claim.json").write_text(json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8")
        claims_ds.append(cid)
        labels.append({
            "claim_id": cid, "scenario": scen, "fraud": fraud_label, "decision": exp_dec, "route": exp_route,
            "required_citations": exp_cites, "format": "sample-claim" if sample_format else "synthetic-dataset",
            "truth": {"incident_date": inc.isoformat(), "peril": peril, "declared_amount_eur": float(declared),
                      "estimate": est_truth, "images": img_truth, "deductible_eur": deductible,
                      "eligible_amount_eur": float(max(0, estimate - deductible)) if exp_dec == "covered" else None},
        })
    (out_dir / "policies.json").write_text(json.dumps(policies, indent=2), encoding="utf-8")
    with (out_dir / "labels.jsonl").open("w", encoding="utf-8") as fh:
        for lab in labels:
            fh.write(json.dumps(lab, ensure_ascii=False) + "\n")
    return labels


def assign_splits(labels: list[dict], seed: int = 13, frac=(0.6, 0.2, 0.2)) -> dict[str, str]:
    """Stratified (by scenario) train/val/test assignment, deterministic."""
    rng = random.Random(seed)
    by: dict[str, list[str]] = {}
    for lab in labels:
        by.setdefault(lab["scenario"], []).append(lab["claim_id"])
    split = {}
    for scen, ids in sorted(by.items()):
        ids = sorted(ids)
        rng.shuffle(ids)
        n = len(ids)
        n_tr, n_va = round(n * frac[0]), round(n * frac[1])
        for j, cid in enumerate(ids):
            split[cid] = "train" if j < n_tr else "val" if j < n_tr + n_va else "test"
    return split
