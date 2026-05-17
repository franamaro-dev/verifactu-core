from __future__ import annotations

from datetime import datetime, timezone

import pytest

from verifactu_core import InvoiceRecord
from verifactu_core.exceptions import ValidationError


def _base(**over):
    kw = dict(
        issuer_nif="B12345678",
        series="A",
        number="0001",
        issue_datetime=datetime(2026, 1, 1, tzinfo=timezone.utc),
        recipient_nif="X1234567L",
        total="10.00",
        tax="2.00",
        description="ok",
    )
    kw.update(over)
    return InvoiceRecord(**kw)


def test_valid_record_builds():
    rec = _base()
    assert rec.invoice_id == "B12345678:A:0001"


def test_record_is_immutable():
    rec = _base()
    with pytest.raises(Exception):
        rec.total = "999.00"  # frozen dataclass


def test_naive_datetime_rejected():
    with pytest.raises(ValidationError):
        _base(issue_datetime=datetime(2026, 1, 1))  # no tzinfo


def test_bad_nif_rejected():
    with pytest.raises(ValidationError):
        _base(issuer_nif="bad nif!")


def test_nif_is_uppercased_and_trimmed():
    rec = _base(issuer_nif="  b12345678 ")
    assert rec.issuer_nif == "B12345678"


def test_tax_cannot_exceed_total():
    with pytest.raises(ValidationError):
        _base(total="10.00", tax="11.00")


def test_negative_total_rejected():
    with pytest.raises(ValidationError):
        _base(total="-1.00", tax="0.00")


def test_empty_series_rejected():
    with pytest.raises(ValidationError):
        _base(series="   ")


def test_non_decimal_amount_rejected():
    with pytest.raises(ValidationError):
        _base(total="abc")


def test_amounts_quantized_to_two_places():
    rec = _base(total="10", tax="2.5")
    assert str(rec.total) == "10.00"
    assert str(rec.tax) == "2.50"
