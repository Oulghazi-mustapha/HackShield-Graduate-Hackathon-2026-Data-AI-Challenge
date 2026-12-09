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
