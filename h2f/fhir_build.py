"""Map HL7 fields onto FHIR resources - the actual bridge this project builds.

Three mappings, each a plain function: PID -> Patient, PV1 -> Encounter, OBX ->
Observation. Every one takes the flat dicts from extract.py and returns a real FHIR
R4 resource dict. A deterministic id is derived from the source data (never random)
so re-converting the same message twice gives you the same resource ids - the same
idempotency idea that matters in every integration pipeline.
"""
from __future__ import annotations

import hashlib

from .loinc_hints import display_for
from .hl7_datetime import hl7_datetime_to_fhir

LOINC = "http://loinc.org"


def _stable_id(*parts: str) -> str:
    """A short, deterministic id from the given parts - stands in for a real
    identity-management step (which would look up or mint a canonical id)."""
    key = "|".join(parts)
    return hashlib.sha1(key.encode()).hexdigest()[:16]


def _hl7_sex_to_fhir_gender(sex: str) -> str:
    return {"M": "male", "F": "female", "O": "other", "U": "unknown"}.get(sex, "unknown")


def build_patient(pid: dict) -> dict:
    """PID -> a FHIR Patient resource."""
    patient_id = pid["patient_id"] or _stable_id("patient", pid["family"], pid["given"])
    resource = {
        "resourceType": "Patient",
        "id": patient_id,
        "identifier": [{"system": "urn:hl7v2:pid-3", "value": pid["patient_id"]}] if pid["patient_id"] else [],
        "name": [{"family": pid["family"], "given": [g for g in [pid["given"], pid["middle"]] if g]}],
        "gender": _hl7_sex_to_fhir_gender(pid["sex"]),
    }
    if pid["date_of_birth"]:
        bd = hl7_datetime_to_fhir(pid["date_of_birth"])
        resource["birthDate"] = bd[:10] if bd else ""
    addr = pid["address"]
    if any(addr.values()):
        resource["address"] = [{
            "line": [addr["street"]] if addr["street"] else [],
            "city": addr["city"], "state": addr["state"], "postalCode": addr["zip"],
        }]
    if pid["phone"]:
        resource["telecom"] = [{"system": "phone", "value": pid["phone"]}]
    return resource


def build_encounter(pv1: dict, patient_id: str) -> dict:
    """PV1 -> a FHIR Encounter resource. patient_class (I/O/E) maps onto FHIR's own
    small v3-ActCode vocabulary for encounter class."""
    class_map = {"I": "IMP", "O": "AMB", "E": "EMER", "P": "PRENC", "R": "AMB"}
    enc_id = pv1["visit_number"] or _stable_id("encounter", patient_id, pv1["admit_date"])
    resource = {
        "resourceType": "Encounter",
        "id": enc_id,
        "status": "finished" if pv1["discharge_date"] else "in-progress",
        "class": {
            "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
            "code": class_map.get(pv1["patient_class"], "AMB"),
        },
        "subject": {"reference": f"Patient/{patient_id}"},
    }
    location_parts = [p for p in [pv1["point_of_care"], pv1["room"], pv1["bed"]] if p]
    if location_parts:
        resource["location"] = [{"location": {"display": "-".join(location_parts)}}]
    period = {}
    if pv1["admit_date"]:
        period["start"] = hl7_datetime_to_fhir(pv1["admit_date"])
    if pv1["discharge_date"]:
        period["end"] = hl7_datetime_to_fhir(pv1["discharge_date"])
    if period:
        resource["period"] = period
    return resource


def build_observation(obx: dict, patient_id: str, encounter_id: str | None = None) -> dict:
    """OBX -> a FHIR Observation resource. The money mapping: OBX-3 carries a coding
    SYSTEM as its third component (LN = LOINC is by far the most common in the wild),
    and we honor whatever the message actually says rather than assuming."""
    code = obx["code"]
    system = LOINC if obx["code_system"] in ("LN", "") else obx["code_system"]
    display = display_for(code, fallback=obx["label"])

    resource = {
        "resourceType": "Observation",
        "id": _stable_id("obs", patient_id, obx["set_id"], code),
        "status": _obx_status_to_fhir(obx["status"]),
        "code": {
            "coding": [{"system": system, "code": code, "display": display}] if code else [],
            "text": display or code,
        },
        "subject": {"reference": f"Patient/{patient_id}"},
    }
    if encounter_id:
        resource["encounter"] = {"reference": f"Encounter/{encounter_id}"}
    if obx["observation_datetime"]:
        resource["effectiveDateTime"] = hl7_datetime_to_fhir(obx["observation_datetime"])

    if obx["value_type"] == "NM":
        try:
            value = float(obx["value"])
        except (TypeError, ValueError):
            value = None
        if value is not None:
            resource["valueQuantity"] = {"value": value, "unit": obx["units"],
                                        "system": "http://unitsofmeasure.org",
                                        "code": obx["units"]}
        else:
            resource["valueString"] = obx["value"]  # numeric type but unparsable value
    else:
        resource["valueString"] = obx["value"]

    if obx["reference_range"]:
        low, _, high = obx["reference_range"].partition("-")
        rng = {}
        if low.strip():
            try:
                rng["low"] = {"value": float(low)}
            except ValueError:
                pass
        if high.strip():
            try:
                rng["high"] = {"value": float(high)}
            except ValueError:
                pass
        if rng:
            resource["referenceRange"] = [rng]

    if obx["abnormal_flag"]:
        interp_map = {"H": "H", "L": "L", "N": "N", "HH": "HH", "LL": "LL"}
        code_i = interp_map.get(obx["abnormal_flag"])
        if code_i:
            resource["interpretation"] = [{
                "coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
                           "code": code_i}]}]
    return resource


def _obx_status_to_fhir(status: str) -> str:
    return {"F": "final", "P": "preliminary", "C": "corrected", "X": "cancelled"}.get(status, "unknown")
