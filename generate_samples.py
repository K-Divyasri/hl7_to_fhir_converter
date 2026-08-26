"""Write the sample HL7 v2 messages this project ships with.

Real HL7 uses \\r (not \\n) between segments, which is easy to mangle by hand-typing
into a text editor - so these are built here as segment lists and joined with \\r.
Deterministic, no Faker needed: a converter project is about the MAPPING, not about
generating variety (Project 3 already covers generating populations of messages).

    python generate_samples.py
"""
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "data" / "sample"


def write(name, segments):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text("\r".join(segments) + "\r", encoding="utf-8")
    print(f"wrote {name} ({len(segments)} segments)")


def seg(name: str, fields: dict, width: int) -> str:
    """Build a segment by FIELD NUMBER instead of hand-counting pipes. A segment
    like PV1 runs 45 fields deep with most of them blank - typing that many pipes
    by hand is exactly how off-by-one bugs get into sample data. `fields` maps
    1-based field number -> value; anything not given is blank."""
    parts = [fields.get(i, "") for i in range(1, width + 1)]
    return name + "|" + "|".join(parts)


# ---------------------------------------------------------------- ADT^A01 (admit)
adt_a01 = [
    "MSH|^~\\&|ADT_APP|MERCY_GENERAL|EHR|MERCY_GENERAL|20250305080700||ADT^A01|MSG74937|P|2.5.1",
    "EVN|A01|20250305080700",
    "PID|1||MRN696853^^^MERCY^MR||Scott^Chad^T||19390131|M|||6317 Patricia Loaf^^Jenniferbury^OR^13900||(555)201-4488|||M||ACC150631",
    seg("PV1", {1: "1", 2: "I", 3: "3W^207^A", 7: "2537^Reed^Erica", 10: "SUR",
               19: "VN736944", 44: "20250305080700"}, width=45),
]

# ------------------------------------------------------------ ADT^A03 (discharge)
adt_a03 = [
    "MSH|^~\\&|ADT_APP|MERCY_GENERAL|EHR|MERCY_GENERAL|20250308113000||ADT^A03|MSG74940|P|2.5.1",
    "EVN|A03|20250308113000",
    "PID|1||MRN696853^^^MERCY^MR||Scott^Chad^T||19390131|M|||6317 Patricia Loaf^^Jenniferbury^OR^13900||(555)201-4488|||M||ACC150631",
    seg("PV1", {1: "1", 2: "I", 3: "3W^207^A", 7: "2537^Reed^Erica", 10: "SUR",
               19: "VN736944", 44: "20250305080700", 45: "20250308113000"}, width=45),
]

# --------------------------------------------------------- ORU^R01 (a metabolic panel)
oru_r01 = [
    "MSH|^~\\&|LAB|MERCY_LAB|EHR|MERCY_GENERAL|20250310050000||ORU^R01|MSG90556|P|2.5.1",
    "PID|1||MRN394838^^^MERCY^MR||Dorsey^Keith^A||20170410|M",
    "PV1|1|O|LAB^^A||||8842^Nguyen^Linh|||GEN",
    "OBR|1|ORD87659|FIL82607|24323-8^Comprehensive metabolic panel^LN|||20250310000000||||||||||||||||||F",
    "OBX|1|NM|2345-7^Glucose^LN||114.7|mg/dL|70-99|H|||F|||20250310050000",
    "OBX|2|NM|2951-2^Sodium^LN||140.2|mmol/L|136-145|N|||F|||20250310050000",
    "OBX|3|NM|2823-3^Potassium^LN||3.9|mmol/L|3.5-5.1|N|||F|||20250310050000",
    "OBX|4|NM|718-7^Hemoglobin^LN||13.8|g/dL|12.0-17.5|N|||F|||20250310050000",
    "OBX|5|NM|6690-2^Leukocytes^LN||9.1|10*3/uL|4.5-11.0|N|||F|||20250310050000",
]

# ------------------------------------------------- ORU^R01 with a missing OBX label
# Realistic gap: the sending system left OBX-3's label blank, relying on the code
# alone. The converter's loinc_hints table fills this in.
oru_r01_sparse = [
    "MSH|^~\\&|LAB|MERCY_LAB|EHR|MERCY_GENERAL|20250311090000||ORU^R01|MSG90600|P|2.5.1",
    "PID|1||MRN500219^^^MERCY^MR||Alvarez^Priya^R||19880622|F",
    "OBR|1|ORD87700|FIL82650|4548-4^^LN|||20250311000000||||||||||||||||||F",
    "OBX|1|NM|4548-4^^LN||7.8|%|4.0-5.6|H|||F|||20250311090000",
]


def main():
    write("adt_a01.hl7", adt_a01)
    write("adt_a03.hl7", adt_a03)
    write("oru_r01.hl7", oru_r01)
    write("oru_r01_sparse.hl7", oru_r01_sparse)
    print("\nSynthetic data only. Never put real patient data in a repo.")


if __name__ == "__main__":
    main()
