"""Deterministic canonical serialization.

The hash is only meaningful if two independent systems derive a
byte-identical string from the same logical invoice. This module is the
frozen, versioned contract for that string.

Canonical format (v1)
----------------------
Fields are emitted in a fixed order and joined with the ASCII Unit
Separator ``\\x1f`` (0x1F). That byte is illegal in every validated
field (NIFs are alphanumeric, amounts are digits, free-text fields are
stripped of control chars), so it cannot be injected to forge a
collision.

    issuer_nif ␟ series ␟ number ␟ issue_datetime ␟ recipient_nif ␟
    total ␟ tax ␟ description

* ``issue_datetime``  -> ``YYYY-MM-DDTHH:MM:SSZ`` (UTC, no microseconds)
* ``total`` / ``tax`` -> fixed 2-decimal string, e.g. ``"12.40"``
* free text           -> control characters rejected, NFC-normalized
"""

from __future__ import annotations

import unicodedata

from .exceptions import ValidationError
from .models import InvoiceRecord

CANONICAL_VERSION = 1

_SEP = "\x1f"  # ASCII Unit Separator - reserved, never appears in a field
_FIELD_ORDER = (
    "issuer_nif",
    "series",
    "number",
    "issue_datetime",
    "recipient_nif",
    "total",
    "tax",
    "description",
)


def _clean_text(value: str, field: str) -> str:
    normalized = unicodedata.normalize("NFC", value)
    for ch in normalized:
        # Reject C0/C1 control characters (covers the separator too).
        if unicodedata.category(ch) == "Cc":
            raise ValidationError(
                f"{field!r} contains a control character (U+{ord(ch):04X})"
            )
    return normalized


def canonicalize(record: InvoiceRecord) -> str:
    """Return the canonical string for ``record``.

    Pure and deterministic: same record in, same string out, on any
    platform, locale or Python build.
    """
    parts = {
        "issuer_nif": record.issuer_nif,
        "series": _clean_text(record.series, "series"),
        "number": _clean_text(record.number, "number"),
        "issue_datetime": record.issue_datetime.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "recipient_nif": record.recipient_nif,
        "total": f"{record.total:.2f}",
        "tax": f"{record.tax:.2f}",
        "description": _clean_text(record.description, "description"),
    }
    return _SEP.join(parts[name] for name in _FIELD_ORDER)
