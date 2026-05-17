"""Immutable, validated invoice record.

The model enforces the *legal-must* invariants at construction time so a
malformed record can never enter a chain. It is intentionally minimal:
the regulation cares about identification, amounts and timing, not about
the dozens of optional commercial fields a real ERP would carry.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from .exceptions import ValidationError

# A pragmatic NIF/CIF/NIE shape check. Full checksum validation is the
# caller's job; here we only guarantee the field is non-empty and uses
# the legal alphabet, so it cannot inject the canonical separator.
_NIF_RE = re.compile(r"^[A-Z0-9]{8,12}$")

_TWO_PLACES = Decimal("0.01")


def _money(value: object, field: str) -> Decimal:
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValidationError(f"{field!r} is not a valid decimal: {value!r}") from exc
    if not dec.is_finite():
        raise ValidationError(f"{field!r} must be finite, got {value!r}")
    return dec.quantize(_TWO_PLACES)


def _nif(value: object, field: str) -> str:
    text = str(value).strip().upper()
    if not _NIF_RE.match(text):
        raise ValidationError(
            f"{field!r} must match {_NIF_RE.pattern}, got {value!r}"
        )
    return text


def _utc(value: datetime, field: str) -> datetime:
    if not isinstance(value, datetime):
        raise ValidationError(f"{field!r} must be a datetime, got {type(value).__name__}")
    if value.tzinfo is None:
        raise ValidationError(f"{field!r} must be timezone-aware")
    # Normalize to UTC, drop sub-second precision: the hash must be stable
    # regardless of the originating timezone or microsecond jitter.
    return value.astimezone(timezone.utc).replace(microsecond=0)


@dataclass(frozen=True, slots=True)
class InvoiceRecord:
    """A single, immutable invoice ready to be chained.

    All fields are normalized and validated in ``__post_init__``. Once
    built, the instance is hashable and safe to canonicalize.
    """

    issuer_nif: str
    series: str
    number: str
    issue_datetime: datetime
    recipient_nif: str
    total: Decimal
    tax: Decimal
    description: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "issuer_nif", _nif(self.issuer_nif, "issuer_nif"))
        object.__setattr__(self, "recipient_nif", _nif(self.recipient_nif, "recipient_nif"))
        object.__setattr__(self, "issue_datetime", _utc(self.issue_datetime, "issue_datetime"))
        object.__setattr__(self, "total", _money(self.total, "total"))
        object.__setattr__(self, "tax", _money(self.tax, "tax"))

        for field in ("series", "number", "description"):
            text = str(getattr(self, field)).strip()
            if not text:
                raise ValidationError(f"{field!r} must not be empty")
            object.__setattr__(self, field, text)

        if self.tax > self.total:
            raise ValidationError(
                f"tax ({self.tax}) cannot exceed total ({self.total})"
            )
        if self.total < Decimal("0.00"):
            raise ValidationError(f"total must be >= 0, got {self.total}")

    @property
    def invoice_id(self) -> str:
        """Stable human identifier: ``issuer:series:number``."""
        return f"{self.issuer_nif}:{self.series}:{self.number}"
