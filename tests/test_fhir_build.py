"""PID -> Patient, PV1 -> Encounter, OBX -> Observation mapping."""

from h2f.extract import read_pid, read_pv1, read_obx
from h2f.fhir_build import build_patient, build_encounter, build_observation
from h2f.parser import parse


def _seg(name: str, fields: dict, width: int) -> str:
    """Build a segment string by FIELD NUMBER rather than hand-counting pipes -
    HL7 test messages are notorious for off-by-one/two errors when typed by hand.
    `fields` maps 1-based field number -> value; anything not given is blank."""
    parts = [fields.get(i, "") for i in range(1, width + 1)]
    return name + "|" + "|".join(parts)


PV1 = _seg("PV1", {
    1: "1", 2: "I", 3: "3W^207^A", 7: "2537^Reed^Erica", 10: "SUR",
    19: "VN736944", 44: "20250305080700", 45: "20250308113000",
}, width=45)

ADT = ("MSH|^~\\&|A|F|E|F|20250305080700||ADT^A01|M1|P|2.5.1\r"
      "PID|1||MRN696853^^^MERCY^MR||Scott^Chad^T||19390131|M|||"
      "6317 Patricia Loaf^^Jenniferbury^OR^13900||(555)201-4488\r"
      + PV1)


def test_build_patient_maps_pid_fields():
    m = parse(ADT)
    pid = read_pid(m)
    p = build_patient(pid)
    assert p["resourceType"] == "Patient"
    assert p["id"] == "MRN696853"
    assert p["name"][0]["family"] == "Scott"
    assert p["name"][0]["given"] == ["Chad", "T"]
    assert p["gender"] == "male"
    assert p["birthDate"] == "1939-01-31"
    assert p["address"][0]["city"] == "Jenniferbury"
    assert p["telecom"][0]["value"] == "(555)201-4488"


def test_patient_without_id_gets_a_stable_derived_id():
    pid = {"patient_id": "", "family": "Doe", "given": "Jane", "middle": "",
          "date_of_birth": "", "sex": "F", "address": {"street": "", "city": "",
          "state": "", "zip": ""}, "phone": ""}
    p1 = build_patient(pid)
    p2 = build_patient(pid)
    assert p1["id"] == p2["id"]        # deterministic, not random
    assert p1["id"]


def test_build_encounter_maps_pv1_and_class():
    m = parse(ADT)
    pv1 = read_pv1(m)
    e = build_encounter(pv1, "MRN696853")
    assert e["resourceType"] == "Encounter"
    assert e["id"] == "VN736944"
    assert e["class"]["code"] == "IMP"          # patient_class "I" -> inpatient
    assert e["subject"]["reference"] == "Patient/MRN696853"
    assert e["status"] == "finished"            # has a discharge date
    assert e["period"]["start"] == "2025-03-05T08:07:00Z"
    assert e["period"]["end"] == "2025-03-08T11:30:00Z"


def test_build_observation_numeric_with_loinc():
    seg = parse(
        "MSH|^~\\&|A|F|E|F|20250101000000||ORU^R01|M1|P|2.5.1\r"
        "OBX|1|NM|2345-7^Glucose^LN||114.7|mg/dL|70-99|H|||F|||20250310050000"
    ).segment("OBX")
    obx = read_obx(seg)
    obs = build_observation(obx, "MRN1", "ENC1")
    assert obs["resourceType"] == "Observation"
    assert obs["code"]["coding"][0]["system"] == "http://loinc.org"
    assert obs["code"]["coding"][0]["code"] == "2345-7"
    assert obs["valueQuantity"]["value"] == 114.7
    assert obs["valueQuantity"]["unit"] == "mg/dL"
    assert obs["status"] == "final"
    assert obs["interpretation"][0]["coding"][0]["code"] == "H"
    assert obs["referenceRange"][0]["low"]["value"] == 70
    assert obs["referenceRange"][0]["high"]["value"] == 99
    assert obs["encounter"]["reference"] == "Encounter/ENC1"


def test_build_observation_fills_in_missing_label_from_loinc_hints():
    seg = parse(
        "MSH|^~\\&|A|F|E|F|20250101000000||ORU^R01|M1|P|2.5.1\r"
        "OBX|1|NM|4548-4^^LN||7.8|%|4.0-5.6|H|||F"
    ).segment("OBX")
    obx = read_obx(seg)
    assert obx["label"] == ""       # the message genuinely sent no label
    obs = build_observation(obx, "MRN1")
    assert "Hemoglobin A1c" in obs["code"]["text"]   # filled in by loinc_hints


def test_build_observation_text_value():
    seg = parse(
        "MSH|^~\\&|A|F|E|F|20250101000000||ORU^R01|M1|P|2.5.1\r"
        "OBX|1|ST|33747-0^General appearance^LN||Well-appearing|||||F"
    ).segment("OBX")
    obx = read_obx(seg)
    obs = build_observation(obx, "MRN1")
    assert obs["valueString"] == "Well-appearing"
    assert "valueQuantity" not in obs
