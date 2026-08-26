"""The REST API - POST raw HL7, get a FHIR Bundle back. This is the exact task an
integration engineer's converter service does daily.

Endpoints:
  GET  /            service info
  GET  /health       liveness check
  POST /convert       body = raw HL7 v2 text -> {"bundle": ..., "validation": ...}

Run it:  uvicorn h2f.api:app --reload      (or: python serve.py)
Docs at: http://127.0.0.1:8000/docs
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request

from .convert import convert_message, message_info
from .parser import HL7ParseError
from .validate import validate

app = FastAPI(
    title="h2f - HL7 v2 to FHIR converter",
    description="POST a raw HL7 v2 message (ADT or ORU) and get back a validated "
                "FHIR R4 transaction Bundle. Synthetic messages only.",
    version="1.0.0",
)


@app.get("/")
def root():
    return {
        "service": "h2f",
        "what": "HL7 v2 -> FHIR R4 converter (ADT -> Patient/Encounter, ORU adds Observations)",
        "endpoints": ["/health", "/convert (POST, raw HL7 text body)", "/docs"],
        "note": "Synthetic HL7 messages only. Never send real PHI to a public demo.",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/convert")
async def convert(request: Request):
    """Body is the raw HL7 v2 message as plain text (Content-Type: text/plain)."""
    raw_bytes = await request.body()
    raw = raw_bytes.decode("utf-8", errors="replace")
    try:
        bundle = convert_message(raw)
        source = message_info(raw)
    except HL7ParseError as e:
        raise HTTPException(status_code=422, detail=f"could not parse HL7 message: {e}")
    return {"bundle": bundle, "source": source, "validation": validate(bundle)}
