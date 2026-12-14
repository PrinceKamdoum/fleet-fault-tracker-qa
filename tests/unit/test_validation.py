"""Input validation: equivalence partitioning and boundary value analysis."""

import pytest

from app.domain import DESCRIPTION_MAX, DESCRIPTION_MIN, validate_fault

pytestmark = pytest.mark.unit


def test_valid_payload_has_no_errors(valid_fault):
    assert validate_fault(valid_fault) == {}


@pytest.mark.parametrize("vehicle_id", ["LO-123", "LOC-1234", "EMUX-12345"])
def test_vehicle_id_valid_partitions(valid_fault, vehicle_id):
    assert "vehicle_id" not in validate_fault({**valid_fault, "vehicle_id": vehicle_id})


@pytest.mark.parametrize(
    "vehicle_id",
    [
        "",  # empty
        "L-123",  # prefix too short (1 letter)
        "LOCOM-123",  # prefix too long (5 letters)
        "LOC-12",  # number too short (2 digits)
        "LOC-123456",  # number too long (6 digits)
        "loc-1234",  # lower case
        "LOC1234",  # missing dash
        "LOC-12a4",  # non-digit in number
    ],
)
def test_vehicle_id_invalid_partitions(valid_fault, vehicle_id):
    assert "vehicle_id" in validate_fault({**valid_fault, "vehicle_id": vehicle_id})


@pytest.mark.parametrize(
    ("length", "is_valid"),
    [
        (DESCRIPTION_MIN - 1, False),
        (DESCRIPTION_MIN, True),
        (DESCRIPTION_MIN + 1, True),
        (DESCRIPTION_MAX - 1, True),
        (DESCRIPTION_MAX, True),
        (DESCRIPTION_MAX + 1, False),
    ],
)
def test_description_length_boundaries(valid_fault, length, is_valid):
    errors = validate_fault({**valid_fault, "description": "x" * length})
    assert ("description" not in errors) is is_valid


def test_description_whitespace_is_not_counted(valid_fault):
    padded = " " * 20 + "x" * (DESCRIPTION_MIN - 1) + " " * 20
    assert "description" in validate_fault({**valid_fault, "description": padded})


@pytest.mark.parametrize("severity", ["low", "medium", "high", "critical", "CRITICAL", " High "])
def test_severity_accepted_case_insensitive(valid_fault, severity):
    assert "severity" not in validate_fault({**valid_fault, "severity": severity})


@pytest.mark.parametrize("severity", ["", "urgent", "none", None])
def test_severity_rejected(valid_fault, severity):
    assert "severity" in validate_fault({**valid_fault, "severity": severity})


def test_component_required_and_limited(valid_fault):
    assert "component" in validate_fault({**valid_fault, "component": "   "})
    assert "component" in validate_fault({**valid_fault, "component": "c" * 61})
    assert "component" not in validate_fault({**valid_fault, "component": "c" * 60})


@pytest.mark.parametrize("field", ["component", "description"])
@pytest.mark.parametrize(
    "value",
    [12345678901, 1234567.891, ["Brake pressure drops"], {"text": "Brake pressure drops"}],
    ids=["int", "float", "list", "dict"],
)
def test_non_string_text_field_is_rejected(valid_fault, field, value):
    # Each value, converted with str(), would be 10-60 characters long and pass the length checks.
    assert field in validate_fault({**valid_fault, field: value})


@pytest.mark.parametrize("field", ["component", "description"])
@pytest.mark.parametrize("value", [True, None], ids=["bool", "null"])
def test_bool_and_null_text_field_is_rejected_as_non_text(valid_fault, field, value):
    # str(True) and str(None) are too short for a description, so check the message, not only the field.
    assert validate_fault({**valid_fault, field: value})[field] == f"{field.capitalize()} must be text."


def test_missing_fields_report_every_error():
    assert set(validate_fault({})) == {"vehicle_id", "component", "severity", "description"}
