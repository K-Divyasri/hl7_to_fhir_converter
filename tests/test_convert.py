"""End-to-end: raw HL7 text -> a FHIR Bundle, for both ADT and ORU."""

import pytest

from h2f import convert_message
from h2f.parser import HL7ParseError


def _seg(name: str, fields: dict, width: int) -> str:
    """Build a segment by field number, not hand-counted pipes (see the note in
    test_fhir_build.py - PV1 runs 45 fields deep and is easy to miscount by hand)."""
    parts = [fields.get(i, "") for i in range(1, width + 1)]
    return name + "|" + "|".join(parts)


PV1 = _seg("PV1", {1: "1", 2: "I", 3: "3W^207^A", 7: "2537^Reed^Erica", 10: "SUR",
                   19: "VN1", 44: "20250305080700"}, width=45)

ADT_A01 = ("MSH|^~\\&|A|F|E|F|20250305080700||ADT^A01|M1|P|2.5.1\r"
          "EVN|A01|20250305080700\r"
          "PID|1||MRN1^^^X^MR||Scott^Chad^T||19390131|M\r"
          + PV1)

ORU_R01 = ("MSH|^~\\&|LAB|F|E|F|20250310050000||ORU^R01|M2|P|2.5.1\r"
          "PID|1||MRN2^^^X^MR||Dorsey^Keith^A||20170410|M\r"
          "OBR|1|O1|F1|24323-8^Comprehensive metabolic panel^LN|||20250310000000||||||||||||||||||F\r"
          "OBX|1|NM|2345-7^Glucose^LN||114.7|mg/dL|70-99|H|||F\r"
          "OBX|2|NM|2951-2^Sodium^LN||140.2|mmol/L|136-145|N|||F")


def test_adt_becomes_patient_plus_encounter():
    bundle = convert_message(ADT_A01)
    assert bundle["resourceType"] == "Bundle"
    assert bundle["type"] == "transaction"
    types = [e["resource"]["resourceType"] for e in bundle["entry"]]
    assert types == ["Patient", "Encounter"]
    # message-type info is NOT stuffed into the bundle (Bundle.meta rejects unknown
    # keys) - it's available separately via message_info().
    assert bundle["identifier"] == {"system": "urn:hl7v2:msh-10", "value": "M1"}
    assert bundle["timestamp"] == "2025-03-05T08:07:00Z"


def test_message_info_reports_type_separately():
    from h2f import message_info
    info = message_info(ADT_A01)
    assert info["message_type"] == "ADT"
    assert info["trigger_event"] == "A01"


def test_oru_becomes_patient_plus_observations():
    bundle = convert_message(ORU_R01)
    types = [e["resource"]["resourceType"] for e in bundle["entry"]]
    assert types == ["Patient", "Observation", "Observation"]
    obs = [e["resource"] for e in bundle["entry"] if e["resource"]["resourceType"] == "Observation"]
    codes = {o["code"]["coding"][0]["code"] for o in obs}
    assert codes == {"2345-7", "2951-2"}
    # every observation must reference the same patient
    pid = bundle["entry"][0]["resource"]["id"]
    assert all(o["subject"]["reference"] == f"Patient/{pid}" for o in obs)


def test_malformed_message_raises_not_silently_drops():
    with pytest.raises(HL7ParseError):
        convert_message("this is not HL7 at all")


def test_bundle_entries_have_fullurl_and_request():
    bundle = convert_message(ADT_A01)
    for e in bundle["entry"]:
        assert e["fullUrl"].startswith("urn:uuid:")
        assert e["request"] == {"method": "POST", "url": e["resource"]["resourceType"]}


def test_conversion_is_deterministic():
    a = convert_message(ADT_A01)
    b = convert_message(ADT_A01)
    assert [e["resource"]["id"] for e in a["entry"]] == [e["resource"]["id"] for e in b["entry"]]
