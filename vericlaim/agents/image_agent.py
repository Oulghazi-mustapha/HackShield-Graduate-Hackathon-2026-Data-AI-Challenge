"""Image specialist with two interchangeable backends behind the same evidence format.

* ``GeometricSvgBackend`` (default, deterministic, offline): parses the synthetic SVG
  scene, finds the vehicle body, wheels/lights (view), red damage overlays (zone, area,
  severity) and quality degradations (blur filter, low opacity, noise, empty scene).
* ``VisionBackend`` (optional, ``VERICLAIM_USE_VISION=1`` + ``VERICLAIM_VISION_WEIGHTS``):
  a segmentation model for real photos. It is disabled by default; if requested but not
  loadable, the agent reports ``unavailable`` -> ``extraction_failed`` and the pipeline
  continues (the rest of the chain is unchanged: same evidence kinds and attributes).

Both backends return :class:`ImageFinding`; only the agent turns findings into evidences.
"""
from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from ..classify import sniff_attachment
from ..models import Evidence, NormalizedClaim
from ..zones import ZONE_LABELS_FR
from .base import AgentResult, TransientAgentError, slug

SVG_NS = "{http://www.w3.org/2000/svg}"

# Quality thresholds (documented; measured on generated variants in eval/image_eval.py)
BLUR_LOW_QUALITY = 6.0      # feGaussianBlur stdDeviation in px (canvas 1200x700)
OPACITY_LOW_QUALITY = 0.35  # effective root opacity
NOISE_LOW_QUALITY = 60      # number of small speckle elements
SEVERITY_BINS = [(0.0, "none"), (1e-9, "minor"), (0.05, "moderate"), (0.15, "severe")]


@dataclass
class ImageFinding:
    status: str  # ok | low_quality | extraction_failed | unavailable
    view: str = "unknown"  # side | front | rear | unknown
    side: str | None = None  # left | right (side view only)
    zone: str | None = None  # canonical code
    severity: str = "none"
    damage_area_ratio: float = 0.0
    n_damage_regions: int = 0
    confidence: float = 0.0
    quality: dict = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    backend: str = "geometric-svg"


# ----------------------------------------------------------------------------------
# geometric backend
# ----------------------------------------------------------------------------------
_NUM = re.compile(r"-?\d*\.?\d+(?:e-?\d+)?")


def _f(v: str | None, default: float = 0.0) -> float:
    try:
        return float(str(v).replace("px", "")) if v is not None else default
    except ValueError:
        return default


def _hex_rgb(color: str | None) -> tuple[int, int, int] | None:
    if not color or not color.startswith("#"):
        return None
    c = color[1:]
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    if len(c) != 6:
        return None
    try:
        return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    except ValueError:
        return None


def _path_bbox(d: str) -> tuple[float, float, float, float] | None:
    """Approximate bbox of an SVG path (control points included; relative cmds handled)."""
    tokens = re.findall(r"[MmLlHhVvQqCcZzTtSsAa]|-?\d*\.?\d+(?:e-?\d+)?", d)
    xs, ys = [], []
    x = y = 0.0
    cmd = None
    i = 0
    nums: list[float] = []

    def flush(c: str, vals: list[float]):
        nonlocal x, y
        if c in "Zz" or not vals:
            return
        rel = c.islower()
        C = c.upper()
        step = {"M": 2, "L": 2, "T": 2, "H": 1, "V": 1, "Q": 4, "S": 4, "C": 6, "A": 7}[C]
        for k in range(0, len(vals) - step + 1, step):
            seg = vals[k:k + step]
            if C == "H":
                x = x + seg[0] if rel else seg[0]
                pts = [(x, y)]
            elif C == "V":
                y = y + seg[0] if rel else seg[0]
                pts = [(x, y)]
            elif C == "A":
                x, y = (x + seg[5], y + seg[6]) if rel else (seg[5], seg[6])
                pts = [(x, y)]
            else:
                pts = []
                for j in range(0, step, 2):
                    px, py = seg[j], seg[j + 1]
                    if rel:
                        px, py = x + px, y + py
                    pts.append((px, py))
                x, y = pts[-1]
            for px, py in pts:
                xs.append(px)
                ys.append(py)

    while i < len(tokens):
        t = tokens[i]
        if re.match(r"[A-Za-z]", t):
            if cmd:
                flush(cmd, nums)
            cmd, nums = t, []
        else:
            nums.append(float(t))
        i += 1
    if cmd:
        flush(cmd, nums)
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def _bbox(el: ET.Element) -> tuple[float, float, float, float] | None:
    tag = el.tag.replace(SVG_NS, "")
    a = el.attrib
    if tag == "rect":
        x, y, w, h = _f(a.get("x")), _f(a.get("y")), _f(a.get("width")), _f(a.get("height"))
        return x, y, x + w, y + h
    if tag == "circle":
        cx, cy, r = _f(a.get("cx")), _f(a.get("cy")), _f(a.get("r"))
        return cx - r, cy - r, cx + r, cy + r
    if tag == "ellipse":
        cx, cy, rx, ry = _f(a.get("cx")), _f(a.get("cy")), _f(a.get("rx")), _f(a.get("ry"))
        return cx - rx, cy - ry, cx + rx, cy + ry
    if tag in ("polygon", "polyline"):
        nums = [float(n) for n in _NUM.findall(a.get("points", ""))]
        if len(nums) < 4:
            return None
        xs, ys = nums[0::2], nums[1::2]
        return min(xs), min(ys), max(xs), max(ys)
    if tag == "path":
        return _path_bbox(a.get("d", ""))
    return None


def _area(b) -> float:
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def _is_damage_color(fill: str | None) -> bool:
    rgb = _hex_rgb(fill)
    if rgb is None:
        return fill in ("red", "crimson", "darkred")
    r, g, b = rgb
    return r >= 170 and g <= 120 and b <= 120


def _is_light_body(fill: str | None) -> bool:
    rgb = _hex_rgb(fill)
    return rgb is not None and min(rgb) >= 225


class GeometricSvgBackend:
    name = "geometric-svg"

    def analyze(self, path: Path) -> ImageFinding:
        kind = sniff_attachment(path)
        if kind in ("missing",):
            return ImageFinding(status="extraction_failed", notes=["file missing"])
        if kind == "empty":
            return ImageFinding(status="low_quality", notes=["empty file"], quality={"empty": True})
        if kind != "svg":
            return ImageFinding(status="unavailable", notes=[f"raster/other image ({kind}) needs the vision backend"])
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as exc:
            return ImageFinding(status="extraction_failed", notes=[f"malformed SVG: {exc}"])

        W = _f(root.get("width"), 0.0)
        H = _f(root.get("height"), 0.0)
        vb = [float(n) for n in _NUM.findall(root.get("viewBox", ""))]
        if (not W or not H) and len(vb) == 4:
            W, H = vb[2], vb[3]
        if not W or not H:
            W, H = 1200.0, 700.0

        # ---- quality: blur filters, opacity, speckle noise -------------------------
        blur = 0.0
        for fe in root.iter(f"{SVG_NS}feGaussianBlur"):
            blur = max(blur, max((float(n) for n in _NUM.findall(fe.get("stdDeviation", "0"))), default=0.0))
        opacity = 1.0
        mirrored = False
        for g in root.iter(f"{SVG_NS}g"):
            if g.get("opacity") is not None:
                opacity = min(opacity, _f(g.get("opacity"), 1.0))
            tr = g.get("transform", "")
            if re.search(r"scale\(\s*-1", tr):
                mirrored = True
        texts = " ".join((el.text or "") for el in root.iter() if el.tag.replace(SVG_NS, "") in ("text", "title", "desc"))

        shapes = []
        for el in root.iter():
            tag = el.tag.replace(SVG_NS, "")
            if tag in ("rect", "circle", "ellipse", "path", "polygon", "polyline"):
                b = _bbox(el)
                if b is not None:
                    shapes.append((tag, el, b))
        speckles = [s for s in shapes if _area(s[2]) < 0.0004 * W * H and s[1].get("data-noise") is not None
                    or (_area(s[2]) < 30 and s[0] in ("rect", "circle"))]
        quality = {"blur_std": blur, "opacity": opacity, "noise_elements": len(speckles)}

        canvas_area = W * H
        body_cands = [s for s in shapes if s[0] == "path" and _is_light_body(s[1].get("fill"))
                      and _area(s[2]) < 0.9 * canvas_area]
        if not body_cands:
            return ImageFinding(status="low_quality", notes=["no vehicle body detected"],
                                quality={**quality, "empty": True}, confidence=0.0)
        body = max(body_cands, key=lambda s: _area(s[2]))[2]
        body_area = _area(body)

        lq_reasons = []
        if blur >= BLUR_LOW_QUALITY:
            lq_reasons.append(f"blur stdDeviation={blur:g} >= {BLUR_LOW_QUALITY:g}")
        if opacity <= OPACITY_LOW_QUALITY:
            lq_reasons.append(f"opacity={opacity:g} <= {OPACITY_LOW_QUALITY:g}")
        if len(speckles) >= NOISE_LOW_QUALITY:
            lq_reasons.append(f"noise elements={len(speckles)} >= {NOISE_LOW_QUALITY}")

        # ---- view: big wheels => side; small round lights => front; rect lights => rear
        circles = [s for s in shapes if s[0] in ("circle", "ellipse")]
        big = [c for c in circles if (c[2][2] - c[2][0]) / 2 >= 0.07 * H]
        small = [c for c in circles if 0.02 * H <= (c[2][2] - c[2][0]) / 2 < 0.07 * H]
        lights_rect = [s for s in shapes if s[0] == "rect" and _hex_rgb(s[1].get("fill"))
                       and _hex_rgb(s[1].get("fill"))[0] > 180 and _hex_rgb(s[1].get("fill"))[2] < 120
                       and _area(s[2]) < 0.01 * canvas_area]
        if len(big) >= 2:
            geo_view = "side"
        elif len(small) >= 2:
            geo_view = "front"
        elif len(lights_rect) >= 2:
            geo_view = "rear"
        else:
            geo_view = "unknown"
        t = texts.lower()
        txt_view = ("side" if re.search(r"lateral|side|cote|portiere", t) else
                    "front" if re.search(r"avant|front", t) else
                    "rear" if re.search(r"arriere|rear", t) else "unknown")
        view = geo_view if geo_view != "unknown" else txt_view
        conf = 0.9
        notes = []
        if geo_view == "unknown":
            conf -= 0.2
            notes.append("view inferred from metadata text only")
        elif txt_view not in ("unknown", geo_view):
            conf -= 0.15
            notes.append(f"geometry says {geo_view} but metadata says {txt_view}")

        # ---- damage overlays --------------------------------------------------------
        dmg = [s for s in shapes if _is_damage_color(s[1].get("fill"))
               and _f(s[1].get("fill-opacity"), 1.0) > 0.15 and _area(s[2]) > 0]
        # keep only overlays that overlap the body
        dmg = [s for s in dmg if not (s[2][2] < body[0] or s[2][0] > body[2] or s[2][3] < body[1] or s[2][1] > body[3])]
        area = sum(_area(s[2]) for s in dmg)
        ratio = area / body_area if body_area else 0.0
        severity = "none"
        for lo, label in SEVERITY_BINS:
            if ratio >= lo and (dmg or label == "none"):
                severity = label
        side = None
        if view == "side":
            side = "right" if mirrored else "left"
        if dmg:
            cx = sum((s[2][0] + s[2][2]) / 2 * _area(s[2]) for s in dmg) / area
            cy = sum((s[2][1] + s[2][3]) / 2 * _area(s[2]) for s in dmg) / area
            rx = (cx - body[0]) / max(body[2] - body[0], 1e-6)
            ry = (cy - body[1]) / max(body[3] - body[1], 1e-6)
            if view == "side":
                # Raw coordinates are in the un-mirrored (left-view) frame, where the vehicle front is
                # on the left; a mirror transform only changes which flank is shown, not the panel.
                part = ("front_wing" if rx < 0.25 else "front_door" if rx < 0.5 else
                        "rear_door" if rx < 0.75 else "rear_wing")
                zone = f"{side}_{part}"
            elif view == "front":
                zone = "front_bumper" if ry >= 0.6 else "front_hood"
            elif view == "rear":
                zone = "rear_bumper" if ry >= 0.6 else "rear_tailgate"
            else:
                zone = None
                conf -= 0.2
        else:
            zone = {"side": f"{side}_side", "front": "front_bumper", "rear": "rear"}.get(view)
            conf -= 0.03  # absence of evidence is slightly weaker than presence
        status = "low_quality" if lq_reasons else "ok"
        if lq_reasons:
            conf = min(conf, 0.3)
            notes += lq_reasons
        else:
            conf -= min(blur / BLUR_LOW_QUALITY, 1.0) * 0.2 + (1 - opacity) * 0.2 + len(speckles) / NOISE_LOW_QUALITY * 0.1
        return ImageFinding(status=status, view=view, side=side, zone=zone, severity=severity,
                            damage_area_ratio=round(ratio, 4), n_damage_regions=len(dmg),
                            confidence=round(max(min(conf, 0.99), 0.05), 3), quality=quality, notes=notes)


class VisionBackend:  # pragma: no cover - optional, disabled by default
    """Optional segmentation backend (e.g. an Ultralytics YOLO-seg checkpoint).

    Same output type as the geometric backend. Not used by tests or the default demo.
    """
    name = "vision-model"

    def __init__(self, weights: str | None):
        self.weights = weights
        self._model = None
        self._error = None
        try:
            if not weights or not Path(weights).exists():
                raise FileNotFoundError(f"weights not found: {weights}")
            from ultralytics import YOLO  # type: ignore
            self._model = YOLO(weights)
        except Exception as exc:
            self._error = str(exc)

    def analyze(self, path: Path) -> ImageFinding:
        if self._model is None:
            return ImageFinding(status="unavailable", notes=[f"vision model unavailable: {self._error}"],
                                backend=self.name)
        try:
            res = self._model.predict(str(path), verbose=False)[0]
        except Exception as exc:
            raise TransientAgentError(str(exc)) from exc
        n = 0 if res.masks is None else len(res.masks)
        area = 0.0 if res.masks is None else float(res.masks.data.sum()) / float(res.masks.data[0].numel())
        severity = "none" if n == 0 else "minor" if area < 0.05 else "moderate" if area < 0.15 else "severe"
        return ImageFinding(status="ok", view="unknown", zone=None, severity=severity, damage_area_ratio=area,
                            n_damage_regions=n, confidence=float(res.boxes.conf.mean()) if n else 0.7,
                            backend=self.name)


def default_backend():
    if os.getenv("VERICLAIM_USE_VISION") == "1":
        return VisionBackend(os.getenv("VERICLAIM_VISION_WEIGHTS"))
    return GeometricSvgBackend()


class ImageAgent:
    name = "image_agent"

    def __init__(self, backend=None):
        self.backend = backend or default_backend()

    def run(self, claim: NormalizedClaim) -> AgentResult:
        images = [a for a in claim.attachments if a.kind == "image"]
        if not images:
            ev = Evidence(
                evidence_id="ev-form-missing-photos", source_type="form", source_ref=f"{claim.source_ref}#/attachments",
                claim="Aucune photo du dommage n'est jointe au dossier.", confidence=1.0,
                attributes={"kind": "missing_evidence", "missing": "photos"}, produced_by=self.name)
            return AgentResult(agent=self.name, status="skipped", evidences=[ev], issues=["no photos"])
        evs, issues, statuses, findings = [], [], [], []
        used_ids: set[str] = set()
        for att in images:
            p = Path(att.path)
            f = self.backend.analyze(p)
            findings.append({"file": p.name, **f.__dict__})
            statuses.append(f.status)
            base = f"ev-image-{slug(p.stem.replace('damage-', ''))}"
            if f.status != "ok":
                eid = base + "-quality"
                while eid in used_ids:
                    eid += "-x"
                used_ids.add(eid)
                issues.append(f"{p.name}: {f.status} ({'; '.join(f.notes)})")
                evs.append(Evidence(
                    evidence_id=eid, source_type="image", source_ref=p.name,
                    claim=f"L'image {p.name} est inexploitable : {'; '.join(f.notes) or f.status}.",
                    confidence=1.0,
                    attributes={"kind": "image_quality", "quality": f.status, "reasons": f.notes,
                                "metrics": f.quality, "backend": f.backend}, produced_by=self.name))
                continue
            label = ZONE_LABELS_FR.get(f.zone or "", f.zone or "zone inconnue")
            if f.severity == "none":
                text = f"La vue {f.view} ({label}) ne montre pas de dommage notable."
                eid = base + "-clear"
            else:
                text = (f"L'image montre un dommage {f.severity} sur la zone {label} "
                        f"({f.damage_area_ratio:.1%} de la carrosserie visible).")
                eid = base + "-damage"
            while eid in used_ids:
                eid += "-x"
            used_ids.add(eid)
            evs.append(Evidence(
                evidence_id=eid, source_type="image", source_ref=f"{p.name}#{f.zone or f.view}",
                claim=text, confidence=f.confidence,
                attributes={"kind": "image_damage", "zone": f.zone, "zone_label": label, "view": f.view,
                            "side": f.side, "severity": f.severity, "damage_area_ratio": f.damage_area_ratio,
                            "n_damage_regions": f.n_damage_regions, "backend": f.backend,
                            "quality_metrics": f.quality, "notes": f.notes}, produced_by=self.name))
        if all(s == "ok" for s in statuses):
            status = "ok"
        elif any(s == "ok" for s in statuses):
            status = "partial" if "extraction_failed" in statuses or "unavailable" in statuses else "low_quality"
        elif "low_quality" in statuses:
            status = "low_quality"
        elif "unavailable" in statuses:
            status = "unavailable"
        else:
            status = "extraction_failed"
        return AgentResult(agent=self.name, status=status, evidences=evs, issues=issues,
                           details={"findings": findings, "backend": getattr(self.backend, "name", "?")})
