import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.prior_auth.schema import PriorAuthExtraction

DATA = Path(__file__).resolve().parents[2] / "data" / "prior_auth"
GOLD = sorted(DATA.glob("*.gold.json"))


def test_dataset_present():
    assert len(GOLD) == 50


@pytest.mark.parametrize("path", GOLD, ids=lambda p: p.name)
def test_gold_matches_schema(path):
    exp = json.loads(path.read_text())["expected"]
    out = PriorAuthExtraction.model_validate(exp)
    assert json.loads(out.model_dump_json()) == exp  # lossless round trip


def test_all_keys_required_but_nullable():
    props = PriorAuthExtraction.model_json_schema()
    assert set(props["required"]) == set(props["properties"])
    exp = json.loads((DATA / "letter_007.gold.json").read_text())["expected"]
    assert PriorAuthExtraction.model_validate(exp).date_of_birth is None


@pytest.mark.parametrize(
    "patch",
    [{"urgency": "ASAP"}, {"provider_npi": "123"}, {"icd10": "nope"}, {"request_date": "03/04/2026"}, {"extra": 1}],
)
def test_rejects_bad_values(patch):
    exp = json.loads((DATA / "letter_001.gold.json").read_text())["expected"] | patch
    with pytest.raises(ValidationError):
        PriorAuthExtraction.model_validate(exp)
