"""The HL7 parser: encoding chars, field/component access, malformed input."""

import pytest

from h2f.parser import parse, HL7ParseError

MSH_ONLY = "MSH|^~\\&|APP|FAC|EHR|FAC|20250101120000||ADT^A01|MSG1|P|2.5.1"


def test_reads_its_own_encoding_characters():
    m = parse(MSH_ONLY)
    assert m.enc == {"field": "|", "comp": "^", "rep": "~", "esc": "\\", "sub": "&"}


def test_msh_fields_index_correctly():
    m = parse(MSH_ONLY)
    assert m.get("MSH", 3) == "APP"
    assert m.get("MSH", 9, comp=1) == "ADT"
    assert m.get("MSH", 9, comp=2) == "A01"


def test_component_and_missing_field():
    raw = MSH_ONLY + "\rPID|1||MRN1^^^X^MR||Scott^Chad^T||19390131|M"
    m = parse(raw)
    assert m.get("PID", 5, comp=1) == "Scott"
    assert m.get("PID", 5, comp=2) == "Chad"
    assert m.get("PID", 999) == ""          # field that doesn't exist
    assert m.get("PID", 5, comp=99) == ""   # component that doesn't exist


@pytest.mark.parametrize("bad,msg", [
    ("", "Empty message"),
    ("   ", "Empty message"),
    ("PID|1||MRN1", "must start with MSH"),
    ("MSH|^~", "too short"),
])
def test_malformed_input_raises(bad, msg):
    with pytest.raises(HL7ParseError, match=msg):
        parse(bad)


def test_tolerates_lf_and_crlf():
    lf = MSH_ONLY.replace("\r", "\n") + "\nPID|1||MRN1"
    crlf = MSH_ONLY + "\r\nPID|1||MRN1"
    assert parse(lf).get("PID", 3, comp=1) == "MRN1"
    assert parse(crlf).get("PID", 3, comp=1) == "MRN1"
