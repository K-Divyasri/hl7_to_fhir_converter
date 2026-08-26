# h2f - an HL7 v2 to FHIR converter

A small FastAPI service that takes a raw HL7 v2 message (ADT or ORU) and returns
a validated FHIR R4 transaction Bundle. This is the exact daily task of an
integration engineer during the industry's HL7-v2-to-FHIR migration, tying
together HL7 parsing, FHIR resource construction, and coding-system lookups
into one pipeline.

## Layout

```
h2f/
├── parser.py         a from-scratch HL7 v2 parser (segments/fields/components)
├── extract.py        read_msh / read_pid / read_pv1 / read_orders (OBR+OBX)
├── loinc_hints.py     a tiny real LOINC table to fill in a missing OBX label
├── hl7_datetime.py    HL7 timestamp -> FHIR ISO 8601
├── fhir_build.py      PID->Patient, PV1->Encounter, OBX->Observation
├── convert.py         orchestrates parse+map into one FHIR Bundle
├── validate.py        structural checks + optional fhir.resources spec validation
└── api.py             the FastAPI app (this is what you deploy)
generate_samples.py    writes data/sample/*.hl7 (ADT^A01, ADT^A03, ORU^R01 x2)
convert_file.py        CLI: convert a .hl7 file to a FHIR Bundle
serve.py                run the API locally (uvicorn)
tests/                  pytest - 28 tests, all offline (no network needed)
```

## Run it

```powershell
python -m venv .venv ; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python generate_samples.py

python convert_file.py --input data/sample/adt_a01.hl7 --validate
python convert_file.py --input data/sample/oru_r01.hl7 --validate
pytest

python serve.py
# then: curl -X POST http://127.0.0.1:8000/convert --data-binary @data/sample/adt_a01.hl7
# or open http://127.0.0.1:8000/docs
```

## The API in ten seconds

```python
from h2f import convert_message, validate, message_info

bundle = convert_message(raw_hl7_text)   # a FHIR R4 transaction Bundle
report = validate(bundle)                 # structural checks + real spec validation
source = message_info(raw_hl7_text)       # {"message_type": "ADT", "trigger_event": "A01", ...}
```

## A real bug this caught, on purpose

Early on, the converter stuffed `{"source_message_type": ..., "source_control_id": ...}`
into the Bundle's `meta` field. It ran fine and looked plausible, right up until
`pip install fhir.resources` and a real spec-level validation pass rejected it:
`Bundle.meta` is a strict FHIR datatype and doesn't allow made-up keys. The fix uses
FHIR's own `Bundle.identifier` and `Bundle.timestamp` fields (built for exactly this)
and moves the message-type info to a side-channel (`message_info()` / the API's
`source` key) instead of inside the resource.

## Honest limits

`fhir_build.py` maps the fields that matter for a clean teaching example (PID, PV1,
OBR/OBX) - a production HL7-to-FHIR engine (Mirth Connect, Rhapsody, an Epic
interface) handles dozens more segments, Z-segments (site-specific extensions), and
edge cases across message versions. The mapping SHAPE here - read a field, look up
its coding system, build the matching FHIR element - is the real thing at any scale.
