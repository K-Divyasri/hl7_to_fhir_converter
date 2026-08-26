"""Bundle validation: structural checks always, spec validation when available."""

from h2f import convert_message, validate, check_bundle_structure

ADT_A01 = ("MSH|^~\\&|A|F|E|F|20250305080700||ADT^A01|M1|P|2.5.1\r"
          "PID|1||MRN1^^^X^MR||Scott^Chad^T||19390131|M\r"
          "PV1|1|I|3W^207^A||||2537^Reed^Erica|||SUR||||||||||VN1"
          "||||||||||||||||||||||||20250305080700")


def test_valid_bundle_has_no_structural_issues():
    bundle = convert_message(ADT_A01)
    issues = check_bundle_structure(bundle)
    assert issues == []


def test_catches_missing_patient():
    bundle = convert_message(ADT_A01)
    bundle["entry"] = [e for e in bundle["entry"] if e["resource"]["resourceType"] != "Patient"]
    issues = check_bundle_structure(bundle)
    assert any("Patient" in i for i in issues)


def test_catches_wrong_top_level_type():
    issues = check_bundle_structure({"resourceType": "Patient"})
    assert any("resourceType" in i for i in issues)


def test_catches_observation_with_no_value_or_code():
    bundle = {
        "resourceType": "Bundle", "type": "transaction",
        "entry": [
            {"resource": {"resourceType": "Patient", "id": "p1", "name": [{"family": "X"}]}},
            {"resource": {"resourceType": "Observation", "id": "o1", "code": {}}},
        ],
    }
    issues = check_bundle_structure(bundle)
    assert any("code" in i for i in issues)
    assert any("value" in i for i in issues)


def test_validate_returns_a_report_shape():
    bundle = convert_message(ADT_A01)
    report = validate(bundle)
    assert report["structural_ok"] is True
    assert report["spec_validation"] in ("passed", "failed", "skipped")
    assert isinstance(report["spec_issues"], list)
