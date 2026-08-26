"""Convert an HL7 v2 timestamp to a FHIR-shaped one.

HL7 timestamps look like YYYYMMDDHHMMSS (or a truncated prefix - just a date is
common). FHIR wants ISO 8601. Shared by fhir_build.py (resource fields) and
convert.py (the Bundle's own timestamp), so it lives in its own small module rather
than one module reaching into another's internals.
"""
from __future__ import annotations


def hl7_datetime_to_fhir(hl7_dt: str) -> str:
    """"20250305080700" -> "2025-03-05T08:07:00Z"; "20250305" -> "2025-03-05".
    Empty or too-short input returns "" rather than raising - a missing timestamp
    is common in real feeds and shouldn't blow up the whole conversion."""
    if not hl7_dt:
        return ""
    digits = "".join(c for c in hl7_dt if c.isdigit())
    if len(digits) < 8:
        return ""
    y, mo, d = digits[0:4], digits[4:6], digits[6:8]
    date_part = f"{y}-{mo}-{d}"
    if len(digits) >= 14:
        h, mi, s = digits[8:10], digits[10:12], digits[12:14]
        return f"{date_part}T{h}:{mi}:{s}Z"
    return date_part
