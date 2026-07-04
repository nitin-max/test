
import pytest
from intake.validator import validate, IngestRejected


def test_happy_path_no_gaps(synthetic_bundle):
    estate = validate(synthetic_bundle)
    assert estate.bundle.synthetic is True
    assert len(estate.bundle.inventory) == 2
    assert estate.gaps == []                      # full notes -> no gap


# --- E1: NDA synthetic guard (AC-4) ---------------------------------------
@pytest.mark.parametrize("synthetic_val", [None, False, "yes", 0, 1])
def test_non_synthetic_rejected(synthetic_bundle, synthetic_val):
    bundle = dict(synthetic_bundle)
    if synthetic_val is None:
        bundle.pop("synthetic", None)
    else:
        bundle["synthetic"] = synthetic_val
    with pytest.raises(IngestRejected) as exc:
        validate(bundle)
    assert exc.value.code == "non_synthetic"


def test_non_synthetic_checked_before_structure():
    # Missing synthetic AND malformed inventory -> still an NDA refusal (E1 first).
    with pytest.raises(IngestRejected) as exc:
        validate({"inventory": "garbage"})
    assert exc.value.code == "non_synthetic"


# --- E2: malformed inventory (AC-5) ---------------------------------------
def test_invalid_json_string_rejected():
    with pytest.raises(IngestRejected) as exc:
        validate("{not valid json")
    assert exc.value.code == "malformed_inventory"


def test_missing_required_field_rejected():
    with pytest.raises(IngestRejected) as exc:
        validate({"synthetic": True, "inventory": [{"name": "x", "type": "vm"}]})  # no id
    assert exc.value.code == "malformed_inventory"
    assert "id" in str(exc.value).lower()


def test_empty_inventory_rejected():
    with pytest.raises(IngestRejected) as exc:
        validate({"synthetic": True, "inventory": []})
    assert exc.value.code == "malformed_inventory"


# --- A1 / A2: gap flags, ingest not blocked (AC-6) ------------------------
def test_absent_notes_flagged(synthetic_bundle):
    b = dict(synthetic_bundle); b.pop("notes")
    estate = validate(b)
    assert "notes_absent" in estate.gaps


def test_partial_notes_flagged(synthetic_bundle):
    b = dict(synthetic_bundle); b["notes"] = "tiny"
    estate = validate(b)
    assert "notes_partial" in estate.gaps


def test_missing_vendor_flagged_per_workload(synthetic_bundle):
    b = dict(synthetic_bundle)
    b["inventory"] = [{"id": "w1", "name": "upf-01", "type": "vm"}]  # no vendor
    estate = validate(b)
    assert estate.per_workload_gaps["w1"] == ["vendor_missing"]