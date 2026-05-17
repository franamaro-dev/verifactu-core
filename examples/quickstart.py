"""Minimal end-to-end example.

Run:  PYTHONPATH=src python examples/quickstart.py
"""

from datetime import datetime, timezone

from verifactu_core import InvoiceChain, InvoiceRecord


def make(number: str, total: str, tax: str) -> InvoiceRecord:
    return InvoiceRecord(
        issuer_nif="B12345678",
        series="A",
        number=number,
        issue_datetime=datetime.now(timezone.utc),
        recipient_nif="X1234567L",
        total=total,
        tax=tax,
        description=f"Invoice {number}",
    )


def main() -> None:
    chain = InvoiceChain()
    chain.append(make("0001", "121.00", "21.00"))
    chain.append(make("0002", "242.00", "42.00"))
    chain.append(make("0003", "60.50", "10.50"))

    for c in chain:
        print(f"#{c.index}  {c.record.invoice_id}  hash={c.hash[:16]}...")

    chain.verify()
    print("\nChain intact [OK]")

    # Simulate fraud: alter invoice #1 in place.
    import dataclasses

    victim = chain[1]
    forged = dataclasses.replace(victim.record, total="999.00")
    chain._records[1] = dataclasses.replace(victim, record=forged)

    broken_at = chain.locate_tamper()
    print(f"Tampering detected at record index: {broken_at}")


if __name__ == "__main__":
    main()
