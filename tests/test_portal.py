"""The review portal: every citation must resolve to an evidence/clause row rendered in the page,
and the fraud waterfall must add up to the stored score."""
import json
import re

from vericlaim.portal import collect, render


def test_every_citation_is_clickable_and_waterfall_adds_up():
    runs, meta = collect(include_generated=False)
    page = render(runs, meta)
    data = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', page, re.S).group(1)
                      .replace("<\/", "</"))
    assert len(data["runs"]) == len(runs) >= 6
    for r in data["runs"]:
        ids = {e["id"] for e in r["evidences"]}
        for c in r["decision"]["citations"]:
            target = "ev-clause-" + c.lower() if re.fullmatch(r"C-\d\d", c) else c
            assert target in ids, (r["claim_id"], c)
        wf = r["fraud"]["waterfall"]
        assert abs(wf[-1]["end"] - r["fraud"]["score"]) < 1e-3
        assert all(s["end"] >= s["start"] for s in wf)
    assert "highlight(" in page and "</script>" in page


def test_damage_parts_are_derived_from_evidence_only():
    from vericlaim.intake import load_dataset
    from vericlaim.orchestrator import Orchestrator
    from vericlaim.portal import damage_parts
    orch = Orchestrator(backoff_s=0.0)
    runs = {c.claim_id: orch.run(c) for c in load_dataset(__import__("conftest").DATASET)}
    p1 = {p["code"]: p for p in damage_parts(runs["CLM-SYN-001"].store)}
    assert p1["left_front_door"]["state"] == "endommage" and p1["left_front_door"]["severity"] == "moderate"
    assert set(p1["left_front_door"]["evidence_ids"]) == {"ev-image-left-side-damage", "ev-pdf-estimate-zone"}
    assert p1["left_front_wing"]["state"] == "devis_seul"          # cited by the estimate, not damaged on the photo
    # damage detected elsewhere on the same photo affirms NOTHING about this part: unknown, not intact
    assert p1["left_rear_door"]["state"] == "non_observe" and p1["left_rear_wing"]["state"] == "non_observe"
    assert not p1["left_front_wing"]["evidence_ids"][1:]          # estimate only, no photo claimed as support
    assert p1["front_bumper"]["state"] == "non_observe"            # no photo of the front in this claim
    p2 = {p["code"]: p for p in damage_parts(runs["CLM-SYN-002"].store)}
    assert p2["front_bumper"]["state"] == "intact"                 # explicit "no damage" affirmation of the front view
    assert p2["front_bumper"]["evidence_ids"] == ["ev-image-front-bumper-clear"]
    assert p2["front_hood"]["state"] == "non_observe"              # the agent affirmed the bumper, not the hood
    assert not any(p["state"] == "endommage" for p in p2.values())
    for run in runs.values():   # every cited id exists in the store
        for p in damage_parts(run.store):
            assert all(run.store.get(e) is not None for e in p["evidence_ids"])


def test_3d_assets_are_local_attributed_and_within_budget():
    import base64
    import hashlib
    import re
    from conftest import ROOT
    vendor = ROOT / "results" / "portal" / "vendor"
    js = (vendor / "carconcept-glb.js").read_text(encoding="ascii")
    glb = base64.b64decode(re.search(r'VERICLAIM_CAR_GLB_B64="([^"]+)"', js).group(1))
    assert glb[:4] == b"glTF" and len(glb) < 8 * 1024 * 1024
    assert hashlib.sha256(glb).hexdigest() in js                      # header documents the exact bytes
    assert b"KHR_draco_mesh_compression" not in glb and b"EXT_meshopt_compression" not in glb \
        and b"KHR_texture_basisu" not in glb                           # nothing that needs a downloaded decoder
    assert (vendor / "model-viewer-umd.min.js").stat().st_size > 0 and (vendor / "LICENSE-model-viewer.txt").exists()
    att = (vendor / "ATTRIBUTION.md").read_text(encoding="utf-8")
    assert "CC BY 4.0" in att and "Modified" in att
    from vericlaim.portal_assets import JS, page
    html = page("{}")
    assert not re.search(r'(?:src|href)\s*=\s*["\']https?://', html)  # no remote script, style, font or image
    assert "loadScript('vendor/model-viewer-umd.min.js')" in JS and "loadScript('vendor/carconcept-glb.js')" in JS
    start = JS.index("function viewDamage(")
    damage_view = JS[start:JS.index("\nfunction ", start + 1)]
    assert "Car Concept" in damage_view and "CC BY 4.0" in damage_view and "modifié" in damage_view  # attribution in the 3D view
    assert "fallback2D" in JS and "webglOK" in JS                      # automatic 2D fallback



def test_intact_is_never_inferred_from_absence_of_detection():
    """Every 'intact' part must cite an image evidence whose severity is 'none' and whose zone covers the part."""
    from vericlaim.intake import load_dataset, load_sample_claim
    from vericlaim.orchestrator import Orchestrator
    from vericlaim.portal import _affirms, damage_parts
    from conftest import DATASET, SAMPLE
    orch = Orchestrator(backoff_s=0.0)
    claims = load_dataset(DATASET) + [load_sample_claim(SAMPLE, DATASET / "policies.json")]
    for c in claims:
        store = orch.run(c).store
        for p in damage_parts(store):
            if p["state"] == "intact":
                evs = [store.get(e) for e in p["evidence_ids"]]
                assert evs and all(e.attributes.get("severity") == "none" and _affirms(e, p["code"]) for e in evs), (c.claim_id, p)


def test_portal_javascript_parses(tmp_path):
    """A JS syntax error blanks the whole portal silently: check it with Node when available."""
    import shutil
    import subprocess
    import pytest
    from vericlaim.portal_assets import JS
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not installed")
    f = tmp_path / "portal.js"
    f.write_text(JS, encoding="utf-8")
    res = subprocess.run([node, "--check", str(f)], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr[:500]
