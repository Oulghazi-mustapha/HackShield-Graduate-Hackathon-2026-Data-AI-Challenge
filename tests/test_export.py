"""One-page decision-dossier PDF and JSON, built from archived results only."""
import json

from pypdf import PdfReader

from conftest import ROOT
from vericlaim.export import MENTION, export


def test_export_is_one_page_with_fingerprint_and_mention(tmp_path):
    j, pdf = export("CLM-SYN-003", out=tmp_path)
    d = json.loads(j.read_text(encoding="utf-8"))
    record = json.loads((ROOT / "results" / "runs" / "CLM-SYN-003" / "decision_record.json").read_text(encoding="utf-8"))
    assert d["audit"]["evidence_store_sha256"] == record["evidence_store_sha256"]
    assert d["decision"]["route"] == "fraud_review" and d["mention"] == MENTION
    reader = PdfReader(str(pdf))
    text = reader.pages[0].extract_text().replace("\n", " ")
    assert len(reader.pages) == 1
    assert record["evidence_store_sha256"] in text.replace(" ", "")
    assert "ne constitue pas une décision d'assurance réelle" in text
    assert all(c in text for c in ("C-01", "C-04", "fraud_review"))
