"""Convert an HL7 v2 file to a FHIR Bundle from the command line - no server needed.

    python convert_file.py --input data/sample/adt_a01.hl7
    python convert_file.py --input data/sample/oru_r01.hl7 --validate
    python convert_file.py --input data/sample/oru_r01.hl7 --out out/bundle.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from h2f import convert_message, validate as validate_bundle
from h2f.parser import HL7ParseError


def main():
    ap = argparse.ArgumentParser(description="Convert an HL7 v2 file to a FHIR Bundle.")
    ap.add_argument("--input", required=True, help="path to a .hl7 file")
    ap.add_argument("--validate", action="store_true", help="print a validation report")
    ap.add_argument("--out", help="write the FHIR Bundle JSON here instead of stdout")
    args = ap.parse_args()

    raw = Path(args.input).read_text(encoding="utf-8")
    try:
        bundle = convert_message(raw)
    except HL7ParseError as e:
        raise SystemExit(f"Could not parse {args.input}: {e}")

    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(bundle, indent=2), encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(json.dumps(bundle, indent=2))

    if args.validate:
        report = validate_bundle(bundle)
        print("\n--- validation ---")
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
