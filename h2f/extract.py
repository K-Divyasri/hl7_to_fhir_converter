"""Pull the fields we care about out of a parsed HL7 message.

This is the "read" half of the converter - plain dicts, no FHIR yet. The "write"
half (fhir_build.py) turns these dicts into FHIR resources. Splitting them keeps the
HL7-reading logic and the FHIR-shaping logic easy to reason about separately, which
matters once you're debugging "is this a parsing bug or a mapping bug?"
"""
from __future__ import annotations

from .parser import parse, Message


def _as_message(m) -> Message:
    return m if isinstance(m, Message) else parse(m)


def read_msh(m: Message) -> dict:
    return {
        "message_type": m.get("MSH", 9, comp=1),
        "trigger_event": m.get("MSH", 9, comp=2),
        "control_id": m.get("MSH", 10),
        "sending_application": m.get("MSH", 3),
        "sending_facility": m.get("MSH", 4),
        "timestamp": m.get("MSH", 7),
        "version": m.get("MSH", 12),
    }


def read_pid(m: Message) -> dict:
    return {
        "patient_id": m.get("PID", 3, comp=1),
        "family": m.get("PID", 5, comp=1),
        "given": m.get("PID", 5, comp=2),
        "middle": m.get("PID", 5, comp=3),
        "date_of_birth": m.get("PID", 7),
        "sex": m.get("PID", 8),
        "address": {
            "street": m.get("PID", 11, comp=1),
            "city": m.get("PID", 11, comp=3),
            "state": m.get("PID", 11, comp=4),
            "zip": m.get("PID", 11, comp=5),
        },
        "phone": m.get("PID", 13, comp=1),
    }


def read_pv1(m: Message) -> dict:
    return {
        "patient_class": m.get("PV1", 2),
        "point_of_care": m.get("PV1", 3, comp=1),
        "room": m.get("PV1", 3, comp=2),
        "bed": m.get("PV1", 3, comp=3),
        "visit_number": m.get("PV1", 19, comp=1),
        "admit_date": m.get("PV1", 44),
        "discharge_date": m.get("PV1", 45),
    }


def read_obr(seg) -> dict:
    return {
        "placer_order_number": seg.get(2, comp=1),
        "filler_order_number": seg.get(3, comp=1),
        "service_code": seg.get(4, comp=1),
        "service_text": seg.get(4, comp=2),
        "observation_datetime": seg.get(7),
    }


def read_obx(seg) -> dict:
    return {
        "set_id": seg.get(1),
        "value_type": seg.get(2),           # NM=numeric, ST=string, TX=text
        "code": seg.get(3, comp=1),
        "label": seg.get(3, comp=2),
        "code_system": seg.get(3, comp=3),  # e.g. LN for LOINC
        "value": seg.get(5),
        "units": seg.get(6, comp=1),
        "reference_range": seg.get(7),
        "abnormal_flag": seg.get(8),
        "status": seg.get(11),              # F=final, P=preliminary
        "observation_datetime": seg.get(14),
    }


def read_orders(m: Message):
    """Walk the segments in order and group each run of OBX under the OBR above it -
    an ORU message can carry several orders (panels), each with its own results."""
    orders = []
    current = None
    for seg in m.segments:
        if seg.name == "OBR":
            current = read_obr(seg)
            current["observations"] = []
            orders.append(current)
        elif seg.name == "OBX":
            if current is None:
                current = {"service_code": "", "service_text": "", "observations": []}
                orders.append(current)
            current["observations"].append(read_obx(seg))
    return orders
