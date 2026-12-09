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
    assert p1["left_rear_door"]["state"] == "intact"               # analysed view, no damage detected
    assert p1["front_bumper"]["state"] == "non_observe"            # no photo of the front in this claim
    p2 = {p["code"]: p for p in damage_parts(runs["CLM-SYN-002"].store)}
    assert p2["front_bumper"]["state"] == "intact" and not any(p["state"] == "endommage" for p in p2.values())
    for run in runs.values():   # every cited id exists in the store
        for p in damage_parts(run.store):
            assert all(run.store.get(e) is not None for e in p["evidence_ids"])
