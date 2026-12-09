import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DATA = ROOT / "data"
SAMPLE = DATA / "sample-claim"
DATASET = DATA / "synthetic-dataset"
SCHEMA = ROOT / "contracts" / "evidence-store.schema.json"


@pytest.fixture(scope="session")
def upstream_schema():
    return json.loads(SCHEMA.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def expected_results():
    return {r["claim_id"]: r for r in json.loads((DATASET / "expected-results.json").read_text(encoding="utf-8"))}
