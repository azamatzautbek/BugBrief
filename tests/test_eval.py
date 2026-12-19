from eval.run_eval import load_dataset, prf
from app.schemas import REQUIRED_FIELDS, SEVERITY_ORDER


def test_dataset_labels_are_valid():
    cases = load_dataset()
    assert len(cases) >= 15
    assert len({c["id"] for c in cases}) == len(cases)
    for c in cases:
        assert set(c["missing"]) <= set(REQUIRED_FIELDS)
        assert c["severity"] in SEVERITY_ORDER


def test_prf():
    assert prf(2, 2, 0) == {"precision": 0.5, "recall": 1.0, "f1": 0.667}
    assert prf(0, 0, 0)["f1"] == 0.0
