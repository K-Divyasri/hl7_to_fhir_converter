"""A tiny, real LOINC lookup table used to fill in a missing display name.

Real HL7 feeds sometimes send OBX-3 as just a bare code with no label component
("2345-7" with nothing after it) - the sending system assumes the receiver already
knows what 2345-7 means. A correct converter should notice the gap and, where it
can, fill it in rather than shipping a FHIR Observation with an empty `text`. This
table is a stand-in for the kind of lookup Project 5's terminology service does for
real, at scale; here it's just enough to teach the idea.

Every code below is a genuine LOINC code.
"""

# code -> display name
LOINC_DISPLAY = {
    "2345-7": "Glucose [Mass/volume] in Serum or Plasma",
    "2951-2": "Sodium [Moles/volume] in Serum or Plasma",
    "2823-3": "Potassium [Moles/volume] in Serum or Plasma",
    "718-7": "Hemoglobin [Mass/volume] in Blood",
    "6690-2": "Leukocytes [#/volume] in Blood by Automated count",
    "4548-4": "Hemoglobin A1c/Hemoglobin.total in Blood",
    "2093-3": "Cholesterol [Mass/volume] in Serum or Plasma",
    "8480-6": "Systolic blood pressure",
    "8462-4": "Diastolic blood pressure",
    "8867-4": "Heart rate",
    "24323-8": "Comprehensive metabolic panel - Serum or Plasma",
}


def display_for(code: str, fallback: str = "") -> str:
    """The known display name for a LOINC code, or `fallback` (typically whatever
    label the message itself carried, even if blank) if we don't recognize it."""
    return LOINC_DISPLAY.get(code, fallback)
