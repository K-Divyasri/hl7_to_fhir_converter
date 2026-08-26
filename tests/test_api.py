"""The FastAPI service, exercised with TestClient (no real server, no network)."""

from fastapi.testclient import TestClient

from h2f.api import app

client = TestClient(app)

ADT_A01 = ("MSH|^~\\&|A|F|E|F|20250305080700||ADT^A01|M1|P|2.5.1\r"
          "PID|1||MRN1^^^X^MR||Scott^Chad^T||19390131|M\r"
          "PV1|1|I|3W^207^A||||2537^Reed^Erica|||SUR||||||||||VN1"
          "||||||||||||||||||||||||20250305080700")


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_convert_endpoint_returns_bundle_and_validation():
    r = client.post("/convert", content=ADT_A01)
    assert r.status_code == 200
    body = r.json()
    assert body["bundle"]["resourceType"] == "Bundle"
    assert body["validation"]["structural_ok"] is True
    assert body["source"]["message_type"] == "ADT"
    types = [e["resource"]["resourceType"] for e in body["bundle"]["entry"]]
    assert types == ["Patient", "Encounter"]


def test_convert_endpoint_422_on_garbage():
    r = client.post("/convert", content="not hl7 at all")
    assert r.status_code == 422
    assert "could not parse" in r.json()["detail"]
