"""h2f - a small HL7 v2 -> FHIR R4 converter.

    from h2f import convert_message, validate
    bundle = convert_message(raw_hl7_text)
    report = validate(bundle)

The FastAPI app lives in h2f.api:app (run: uvicorn h2f.api:app --reload).
"""
from .parser import parse, Message, Segment, HL7ParseError
from .convert import convert_message, message_info
from .validate import validate, check_bundle_structure, validate_with_fhir_resources

__all__ = [
    "parse", "Message", "Segment", "HL7ParseError",
    "convert_message", "message_info",
    "validate", "check_bundle_structure", "validate_with_fhir_resources",
]
