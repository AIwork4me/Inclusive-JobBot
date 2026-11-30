"""R-0 wire-evidence capture (R0-D04, order section 7).

Lossless provider wire evidence: the complete raw request and the
complete raw response are preserved, and wire fields are classified
into explicit states instead of being collapsed by ``or ""`` chains:

- FIELD_ABSENT / FIELD_NULL / FIELD_EMPTY_STRING / FIELD_NONEMPTY /
  FIELD_INVALID_TYPE for JSON message fields,
- RESPONSE_MISSING / RESPONSE_TRUNCATED / RESPONSE_OK for the
  response envelope.

Missing telemetry is never replaced by zero. Retokenized estimates are
never substituted for real token counters (order section 7: "Do not
silently substitute retokenized text length for actual generated-token
telemetry").

CAPTURE_IMPLEMENT_ID identifies this capture implementation; it is part
of the trial identity (R0-D03) and differs from the historical (sealed
48H) capture semantics by construction.
"""
from __future__ import annotations

import hashlib

#: identity of THIS capture implementation (14A R-0 wire capture).
#: Historical sealed-48H capture recorded only ``message.content``;
#: the 007c432 extension added ``reasoning_content`` without field
#: states or raw-envelope preservation. This ID changes whenever the
#: capture semantics change (identity contract, order section 6).
CAPTURE_IMPLEMENT_ID = "n14a-r0-wire-capture-v1"

FIELD_ABSENT = "FIELD_ABSENT"
FIELD_NULL = "FIELD_NULL"
FIELD_EMPTY_STRING = "FIELD_EMPTY_STRING"
FIELD_NONEMPTY = "FIELD_NONEMPTY"
FIELD_INVALID_TYPE = "FIELD_INVALID_TYPE"

RESPONSE_OK = "RESPONSE_OK"
RESPONSE_TRUNCATED = "RESPONSE_TRUNCATED"
RESPONSE_MISSING = "RESPONSE_MISSING"
TRANSPORT_ERROR = "TRANSPORT_ERROR"


def field_state(obj: dict | None, key: str) -> str:
    """Classify ``obj[key]`` into an explicit wire field state.

    Never collapses distinct states: absence, null, empty string,
    non-empty string and wrong-typed values are all different wire
    facts (order section 7)."""
    if not isinstance(obj, dict) or key not in obj:
        return FIELD_ABSENT
    v = obj[key]
    if v is None:
        return FIELD_NULL
    if isinstance(v, str):
        return FIELD_NONEMPTY if v else FIELD_EMPTY_STRING
    return FIELD_INVALID_TYPE


def state_text(state: str, obj: dict | None, key: str) -> str | None:
    """The extracted text for a field, ONLY when the state is a real
    string value. Missing telemetry stays None (never zero, never "")."""
    if state == FIELD_NONEMPTY:
        return obj[key]
    if state == FIELD_EMPTY_STRING:
        return ""
    return None


def response_state(choices: list | None, finish_reason) -> str:
    if not choices:
        return RESPONSE_MISSING
    if finish_reason == "length":
        return RESPONSE_TRUNCATED
    return RESPONSE_OK


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()
