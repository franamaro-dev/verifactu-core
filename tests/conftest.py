from __future__ import annotations

from datetime import datetime, timezone

import pytest

from verifactu_core import InvoiceRecord


@pytest.fixture
def record() -> InvoiceRecord:
    return InvoiceRecord(
        issuer_nif="B12345678",
        series="A",
        number="0001",
        issue_datetime=datetime(2026, 1, 15, 10, 30, 0, tzinfo=timezone.utc),
        recipient_nif="X1234567L",
        total="121.00",
        tax="21.00",
        description="Consulting services - January",
    )


@pytest.fixture
def make_record():
    def _make(number: str = "0001", total: str = "121.00", tax: str = "21.00"):
        return InvoiceRecord(
            issuer_nif="B12345678",
            series="A",
            number=number,
            issue_datetime=datetime(2026, 1, 15, 10, 30, 0, tzinfo=timezone.utc),
            recipient_nif="X1234567L",
            total=total,
            tax=tax,
            description=f"Invoice {number}",
        )

    return _make
