"""Validate the FHIR output - because "it parsed" and "it's a correct FHIR resource"
are two different claims, and only the second one is worth anything.

Two levels, same idea as the offline/live split elsewhere in this roadmap - except
here BOTH run with no network. It's an optional-DEPENDENCY split instead:

  - Always available: a small set of hand-rolled structural checks (does every
    entry have a resourceType, does a Patient have a name, does an Observation have
    a code and a value). No install needed.
  - If `fhir.resources` is installed: real, spec-level validation using HL7's own
    Pydantic models for FHIR R4 - the same library a production system would use.
    We try it, and fall back to "not installed" rather than crashing if it's absent.
"""
from __future__ import annotations


def check_bundle_structure(bundle: dict) -> list[str]:
    """Hand-rolled structural checks. Returns a list of problems; an empty list
    means the bundle passed. This is NOT a substitute for real schema validation -
    it's the minimum sanity check you can run with zero dependencies."""
    issues = []
    if bundle.get("resourceType") != "Bundle":
        issues.append("top-level resourceType is not 'Bundle'")
        return issues
    if bundle.get("type") != "transaction":
        issues.append(f"expected a transaction Bundle, got type={bundle.get('type')!r}")

    entries = bundle.get("entry", [])
    if not entries:
        issues.append("bundle has no entries")

    patients = [e for e in entries if e.get("resource", {}).get("resourceType") == "Patient"]
    if len(patients) != 1:
        issues.append(f"expected exactly 1 Patient resource, found {len(patients)}")
    else:
        # A Patient always HAS a `name` list (build_patient never omits it), but the
        # entries inside it can be blank if PID-5 itself was empty - check for real
        # content, not just that the list exists, or this check can never fire.
        names = patients[0]["resource"].get("name", [])
        if not any(n.get("family") or n.get("given") for n in names):
            issues.append("Patient resource has no name")

    for e in entries:
        res = e.get("resource", {})
        rt = res.get("resourceType")
        if not rt:
            issues.append("an entry is missing resourceType")
            continue
        if not res.get("id"):
            issues.append(f"{rt} resource is missing an id")
        if rt == "Observation":
            if not res.get("code", {}).get("coding") and not res.get("code", {}).get("text"):
                issues.append(f"Observation {res.get('id')} has no code")
            has_value = any(k.startswith("value") for k in res)
            if not has_value:
                issues.append(f"Observation {res.get('id')} has no value")
    return issues


def fhir_resources_available() -> bool:
    try:
        import fhir.resources  # noqa: F401
        return True
    except ImportError:
        return False


def validate_with_fhir_resources(bundle: dict):
    """Run real FHIR R4 validation with the `fhir.resources` library (Pydantic
    models built from HL7's own StructureDefinitions). Returns (ok, issues) where
    issues is a list of strings, or (None, ["fhir.resources not installed"]) if the
    optional dependency isn't there - the caller decides whether that's fatal."""
    if not fhir_resources_available():
        return None, ["fhir.resources not installed - run `pip install fhir.resources` "
                      "for full spec validation; falling back to structural checks."]

    from fhir.resources.R4B.bundle import Bundle as FhirBundle

    try:
        FhirBundle.model_validate(bundle)
        return True, []
    except Exception as e:  # pydantic ValidationError, but keep this dependency-light
        return False, [str(e)]


def validate(bundle: dict) -> dict:
    """The one function callers use: always run the structural checks, and add the
    real spec validation on top if the library is available."""
    structural = check_bundle_structure(bundle)
    ok, spec_issues = validate_with_fhir_resources(bundle)
    return {
        "structural_ok": not structural,
        "structural_issues": structural,
        "spec_validation": "passed" if ok else ("failed" if ok is False else "skipped"),
        "spec_issues": spec_issues,
    }
