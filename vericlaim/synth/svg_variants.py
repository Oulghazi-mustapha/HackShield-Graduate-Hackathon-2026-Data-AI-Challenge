"""Programmatic variants of the three provided SVG scenes, with ground truth.

We start from the repository SVGs, strip the original damage overlay and the descriptive
texts (so the agent cannot read the answer), then: place a damage overlay on a chosen
panel, vary its area (severity), optionally mirror the scene (right flank), and degrade
quality (blur / low opacity / speckle noise / empty file / truncated XML).

Severity ground truth is the *intended* damage class, sampled from OVERLAPPING area ranges
(minor 0.8-6 %, moderate 4-16 %, severe 13-35 % of the body bbox): area alone cannot
perfectly separate classes near the boundaries, so the measured accuracy is not 100 % by
construction.
"""
from __future__ import annotations

import random
import re
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "data" / "sample-claim"
BASES = {"side": "damage-left-side.svg", "front": "damage-front-bumper.svg", "rear": "damage-rear-view.svg"}

# body bounding boxes of the three base scenes (x0, y0, x1, y1), from their outline paths
BODY = {"side": (170, 245, 1030, 460), "front": (250, 180, 950, 470), "rear": (245, 175, 955, 470)}
# panel extents along the body length; damage centres are sampled over the WHOLE panel,
# including next to its borders, so polygon/ellipse overlays can straddle two panels.
SIDE_PANELS = {"front_wing": (0.0, 0.25), "front_door": (0.25, 0.5), "rear_door": (0.5, 0.75),
               "rear_wing": (0.75, 1.0)}
SEV_AREA = {"minor": (0.008, 0.06), "moderate": (0.04, 0.16), "severe": (0.13, 0.35)}


@dataclass
class VariantTruth:
    file: str
    view: str
    side: str | None
    zone: str | None
    severity: str
    quality: str  # ok | low_quality | unreadable
    degradation: str
    area_ratio: float


def _clean_base(view: str) -> str:
    s = (SAMPLE / BASES[view]).read_text(encoding="utf-8")
    # remove original damage overlay (red) + its white check mark, and every text/title/desc
    s = re.sub(r'\s*<path d="M465 280[^>]*/>', "", s)
    s = re.sub(r'\s*<path d="M500 320[^>]*/>', "", s)
    s = re.sub(r"<title[^>]*>.*?</title>", "<title>VARIANTE SYNTHETIQUE</title>", s, flags=re.S)
    s = re.sub(r"<desc[^>]*>.*?</desc>", "", s, flags=re.S)
    s = re.sub(r"\s*<text[^>]*>.*?</text>", "", s, flags=re.S)
    return s


def _damage_shape(rng: random.Random, view: str, zone_part: str, severity: str) -> tuple[str, float]:
    x0, y0, x1, y1 = BODY[view]
    bw, bh = x1 - x0, y1 - y0
    target = rng.uniform(*SEV_AREA[severity]) * bw * bh
    aspect = rng.uniform(0.8, 1.8)
    w = (target * aspect) ** 0.5
    h = target / w
    if view == "side":
        lo, hi = SIDE_PANELS[zone_part]
        cx = x0 + bw * rng.uniform(lo + 0.005, hi - 0.005)
        cy = y0 + bh * rng.uniform(0.35, 0.7)
    elif zone_part in ("bumper",):
        cx = x0 + bw * rng.uniform(0.3, 0.7)
        cy = y0 + bh * rng.uniform(0.72, 0.9)
    else:  # hood / tailgate
        cx = x0 + bw * rng.uniform(0.3, 0.7)
        cy = y0 + bh * rng.uniform(0.2, 0.45)
    h = min(h, bh * 0.9)
    w = target / h
    xa, ya = cx - w / 2, cy - h / 2
    color = rng.choice(["#dc4b4b", "#d23c3c", "#e05050", "#c83737"])
    shape = rng.choice(["rect", "rect", "ellipse", "polygon"])
    if shape == "rect":
        el = (f'<rect x="{xa:.1f}" y="{ya:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{color}" '
              f'fill-opacity=".72" stroke="#a82222" stroke-width="6" stroke-dasharray="14 10"/>')
    elif shape == "ellipse":
        el = (f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{w / 2:.1f}" ry="{h / 2:.1f}" fill="{color}" '
              f'fill-opacity=".7"/>')
    else:
        pts = [(xa, ya + h * 0.2), (xa + w * 0.6, ya), (xa + w, ya + h * 0.5), (xa + w * 0.7, ya + h), (xa + w * 0.1, ya + h)]
        el = f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="{color}" fill-opacity=".7"/>'
    return el, (w * h) / (bw * bh)


def make_variant(rng: random.Random, out_path: Path, view: str, severity: str, zone_part: str | None,
                 mirrored: bool = False, degradation: str = "none", secondary: bool = False) -> VariantTruth:
    s = _clean_base(view)
    area = 0.0
    insert = ""
    if severity != "none":
        el, area = _damage_shape(rng, view, zone_part, severity)
        insert = el
        if secondary:  # a smaller second impact on another panel; ground truth stays the primary zone
            parts = [p for p in (SIDE_PANELS if view == "side" else ["bumper", "hood" if view == "front" else "tailgate"])
                     if p != zone_part]
            el2, a2 = _damage_shape(rng, view, rng.choice(parts), "minor")
            if a2 < 0.6 * area:
                insert += el2
    body_end = s.rindex("</svg>")
    s = s[:body_end] + insert + "\n" + s[body_end:]
    if mirrored:
        head_end = s.index(">", s.index("<svg")) + 1
        s = s[:head_end] + '<g transform="translate(1200,0) scale(-1,1)">' + s[head_end:].replace("</svg>", "</g></svg>")
    quality = "ok"
    if degradation.startswith("blur"):
        std = float(degradation.split(":")[1])
        head_end = s.index(">", s.index("<svg")) + 1
        s = (s[:head_end] + f'<defs><filter id="b"><feGaussianBlur stdDeviation="{std}"/></filter></defs><g filter="url(#b)">'
             + s[head_end:].replace("</svg>", "</g></svg>"))
        quality = "low_quality" if std >= 6 else "ok"
    elif degradation.startswith("opacity"):
        op = float(degradation.split(":")[1])
        head_end = s.index(">", s.index("<svg")) + 1
        s = s[:head_end] + f'<g opacity="{op}">' + s[head_end:].replace("</svg>", "</g></svg>")
        quality = "low_quality" if op <= 0.35 else "ok"
    elif degradation.startswith("noise"):
        n = int(degradation.split(":")[1])
        dots = "".join(f'<circle data-noise="1" cx="{rng.uniform(0, 1200):.0f}" cy="{rng.uniform(0, 700):.0f}" r="2" '
                       f'fill="#{rng.randint(0, 0xffffff):06x}"/>' for _ in range(n))
        s = s.replace("</svg>", dots + "</svg>")
        quality = "low_quality" if n >= 60 else "ok"
    elif degradation == "empty":
        s, quality = "", "low_quality"
    elif degradation == "truncated":
        s, quality = s[: len(s) // 2], "unreadable"
    out_path.write_text(s, encoding="utf-8")
    side = None
    if view == "side":
        side = "right" if mirrored else "left"
        zone = f"{side}_{zone_part}" if severity != "none" else f"{side}_side"
    elif view == "front":
        zone = ("front_bumper" if zone_part == "bumper" else "front_hood") if severity != "none" else "front_bumper"
    else:
        zone = ("rear_bumper" if zone_part == "bumper" else "rear_tailgate") if severity != "none" else "rear"
    return VariantTruth(file=out_path.name, view=view, side=side, zone=zone, severity=severity, quality=quality,
                        degradation=degradation, area_ratio=round(area, 4))


def random_variant(rng: random.Random, out_path: Path, *, view: str | None = None, severity: str | None = None,
                   zone_part: str | None = None, degradation_rate: float = 0.25) -> VariantTruth:
    view = view or rng.choice(["side", "side", "front", "rear"])
    severity = severity or rng.choice(["none", "minor", "moderate", "moderate", "severe"])
    if zone_part is None:
        zone_part = rng.choice(list(SIDE_PANELS)) if view == "side" else rng.choice(["bumper", "bumper", "hood" if view == "front" else "tailgate"])
    mirrored = view == "side" and rng.random() < 0.4
    deg = "none"
    if rng.random() < degradation_rate:
        deg = rng.choice(["blur:2", "blur:4", "blur:7", "blur:10", "opacity:0.6", "opacity:0.25", "noise:20",
                          "noise:90", "empty", "truncated"])
    secondary = severity != "none" and rng.random() < 0.2
    return make_variant(rng, out_path, view, severity, zone_part, mirrored, deg, secondary)


def truth_dict(t: VariantTruth) -> dict:
    return asdict(t)
