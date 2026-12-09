"""Canonical vehicle-zone vocabulary shared by the image agent, the document agent and
the consistency auditor, so that cross-modal comparisons are exact-match, not fuzzy."""
from __future__ import annotations

import re
import unicodedata

# canonical code -> French label
ZONE_LABELS_FR = {
    "left_front_wing": "aile avant gauche", "left_front_door": "portiere avant gauche",
    "left_rear_door": "portiere arriere gauche", "left_rear_wing": "aile arriere gauche",
    "right_front_wing": "aile avant droite", "right_front_door": "portiere avant droite",
    "right_rear_door": "portiere arriere droite", "right_rear_wing": "aile arriere droite",
    "front_bumper": "pare-chocs avant", "front_hood": "capot",
    "rear_bumper": "pare-chocs arriere", "rear_tailgate": "hayon",
    "left_side": "flanc gauche", "right_side": "flanc droit", "front": "face avant", "rear": "arriere",
    "engine": "moteur",
}

# Damage severity -> plausible repair-cost band in EUR. SYNTHETIC ASSUMPTION documented in
# the report; the claim generator samples honest amounts from the same table.
COST_BANDS_EUR = {
    "none": (0.0, 400.0),
    "minor": (200.0, 1200.0),
    "moderate": (800.0, 3200.0),
    "severe": (2500.0, 9000.0),
}
SEVERITY_ORDER = ["none", "minor", "moderate", "severe"]


def _n(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()


def coarse(code: str) -> set[str]:
    """Coarse regions of a canonical zone: {'front','rear','side','left','right'}."""
    out: set[str] = set()
    if code.startswith("left"):
        out |= {"side", "left"}
    elif code.startswith("right"):
        out |= {"side", "right"}
    elif code.startswith("front"):
        out.add("front")
    elif code.startswith("rear"):
        out.add("rear")
    if code == "engine":
        out.add("engine")
    return out


def parse_zone_text(text: str | None) -> list[str]:
    """Map free text such as 'aile avant gauche et portiere avant gauche' to canonical codes."""
    if not text:
        return []
    codes: list[str] = []
    for part in re.split(r"\bet\b|\band\b|,|;|/|\+", _n(text)):
        p = part.strip()
        if not p:
            continue
        side = "left" if re.search(r"gauche|\bleft\b", p) else "right" if re.search(r"droit|\bright\b", p) else None
        fb = "front" if re.search(r"avant|\bfront\b", p) else "rear" if re.search(r"arriere|\brear\b", p) else None
        code = None
        if re.search(r"pare.?chocs?|bumper", p):
            code = f"{fb or 'front'}_bumper"
        elif re.search(r"capot|\bhood\b|bonnet", p):
            code = "front_hood"
        elif re.search(r"hayon|coffre|tailgate|trunk", p):
            code = "rear_tailgate"
        elif re.search(r"portiere|porte|\bdoor\b", p):
            code = f"{side or 'left'}_{fb or 'front'}_door"
        elif re.search(r"\baile\b|wing|fender", p):
            code = f"{side or 'left'}_{fb or 'front'}_wing"
        elif re.search(r"moteur|engine", p):
            code = "engine"
        elif re.search(r"flanc|lateral|side", p):
            code = f"{side or 'left'}_side"
        if code and code not in codes:
            codes.append(code)
    return codes


def zones_compatible(a: list[str] | set[str], b: list[str] | set[str]) -> bool:
    """True if two canonical zone sets overlap exactly or share a coarse side region."""
    a, b = set(a), set(b)
    if not a or not b:
        return True  # nothing to compare -> no contradiction
    if a & b:
        return True
    ca = set().union(*(coarse(x) for x in a))
    cb = set().union(*(coarse(x) for x in b))
    # side vs side on the same flank is compatible; front vs left is not
    flank_a, flank_b = ca & {"left", "right"}, cb & {"left", "right"}
    if flank_a and flank_b:
        return bool(flank_a & flank_b)
    return bool((ca & cb) - {"side"}) or ({"side"} <= ca and {"side"} <= cb)
