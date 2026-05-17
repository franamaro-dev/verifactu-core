from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from verifactu_core import InvoiceRecord, canonicalize
from verifactu_core.exceptions import ValidationError


def test_canonical_is_deterministic(record):
    assert canonicalize(record) == canonicalize(record)


def test_canonical_field_order_and_separator(record):
    parts = canonicalize(record).split("\x1f")
    assert parts == [
        "B12345678",
        "A",
        "0001",
        "2026-01-15T10:30:00Z",
        "X1234567L",
        "121.00",
        "21.00",
        "Consulting services - January",
    ]


def test_timezone_does_not_change_canonical():
    utc = InvoiceRecord(
        issuer_nif="B12345678", series="A", number="1",
        issue_datetime=datetime(2026, 1, 15, 10, 30, tzinfo=timezone.utc),
        recipient_nif="X1234567L", total="1.00", tax="0.00", description="x",
    )
    madrid = InvoiceRecord(
        issuer_nif="B12345678", series="A", number="1",
        issue_datetime=datetime(2026, 1, 15, 11, 30, tzinfo=ZoneInfo("Europe/Madrid")),
        recipient_nif="X1234567L", total="1.00", tax="0.00", description="x",
    )
    # 11:30 Madrid (UTC+1 in January) == 10:30 UTC -> identical canonical
    assert canonicalize(utc) == canonicalize(madrid)


def test_amount_precision_is_normalized():
    a = InvoiceRecord(
        issuer_nif="B12345678", series="A", number="1",
        issue_datetime=datetime(2026, 1, 1, tzinfo=timezone.utc),
        recipient_nif="X1234567L", total="12.4", tax="0", description="x",
    )
    assert "\x1f12.40\x1f" in canonicalize(a)


def test_control_character_in_text_is_rejected():
    rec = InvoiceRecord(
        issuer_nif="B12345678", series="A", number="1",
        issue_datetime=datetime(2026, 1, 1, tzinfo=timezone.utc),
        recipient_nif="X1234567L", total="1.00", tax="0.00", description="ok",
    )
    object.__setattr__(rec, "description", "bad\x1finjection")
    with pytest.raises(ValidationError):
        canonicalize(rec)


def test_unicode_is_nfc_normalized():
    # 'é' as NFD (e + combining acute) vs NFC (single codepoint) -> same canonical
    nfd = InvoiceRecord(
        issuer_nif="B12345678", series="A", number="1",
        issue_datetime=datetime(2026, 1, 1, tzinfo=timezone.utc),
        recipient_nif="X1234567L", total="1.00", tax="0.00",
        description="café",
    )
    nfc = InvoiceRecord(
        issuer_nif="B12345678", series="A", number="1",
        issue_datetime=datetime(2026, 1, 1, tzinfo=timezone.utc),
        recipient_nif="X1234567L", total="1.00", tax="0.00",
        description="café",
    )
    assert canonicalize(nfd) == canonicalize(nfc)
