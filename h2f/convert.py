"""The whole pipeline in one function: raw HL7 text in, a FHIR transaction Bundle
out. This is what the CLI and the API both call.
"""
from __future__ import annotations

from .parser import parse, HL7ParseError
from .extract import read_msh, read_pid, read_pv1, read_orders
from .fhir_build import build_patient, build_encounter, build_observation
from .hl7_datetime import hl7_datetime_to_fhir


def _entry(resource: dict) -> dict:
    return {
        "fullUrl": f"urn:uuid:{resource['resourceType']}-{resource['id']}",
        "resource": resource,
        "request": {"method": "POST", "url": resource["resourceType"]},
    }


def message_info(raw: str) -> dict:
    """Just the MSH header, parsed. Useful on its own when you want to know what
    kind of message this is without building the whole Bundle."""
    return read_msh(parse(raw))


def convert_message(raw: str) -> dict:
    """Parse `raw` HL7 v2 text and return a FHIR R4 transaction Bundle. Dispatches on
    the message type in MSH-9: ADT -> Patient (+ Encounter if PV1 present), ORU ->
    Patient (+ Encounter) + one Observation per OBX. Raises HL7ParseError on
    malformed input - the caller (CLI or API) decides how to report that.

    The HL7 control id and timestamp go into Bundle.identifier and Bundle.timestamp -
    real FHIR fields meant for exactly this - rather than a made-up "meta" dict.
    Bundle.meta is a strict FHIR Meta datatype and rejects unknown keys (a real
    fhir.resources validation run catches this immediately - see knowledge/04 for
    the story of finding this bug); if you want to know the source message TYPE
    (ADT vs ORU), call message_info(raw) separately - it's not something a Bundle
    resource itself has a field for, so it doesn't belong inside one.
    """
    m = parse(raw)  # raises HL7ParseError on garbage input
    msh = read_msh(m)
    message_type = msh["message_type"]

    pid = read_pid(m)
    patient = build_patient(pid)
    entries = [_entry(patient)]

    encounter_id = None
    if m.segment("PV1"):
        pv1 = read_pv1(m)
        encounter = build_encounter(pv1, patient["id"])
        encounter_id = encounter["id"]
        entries.append(_entry(encounter))

    if message_type == "ORU":
        for order in read_orders(m):
            for obx in order["observations"]:
                obs = build_observation(obx, patient["id"], encounter_id)
                entries.append(_entry(obs))

    bundle = {
        "resourceType": "Bundle",
        "type": "transaction",
        "entry": entries,
    }
    if msh["control_id"]:
        bundle["identifier"] = {"system": "urn:hl7v2:msh-10", "value": msh["control_id"]}
    ts = hl7_datetime_to_fhir(msh["timestamp"])
    if ts:
        bundle["timestamp"] = ts if "T" in ts else f"{ts}T00:00:00Z"
    return bundle
