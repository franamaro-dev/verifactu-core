"""These tests assert the *security property the law cares about*:
any post-hoc alteration of an issued invoice is detected and localized.
"""

from __future__ import annotations

import dataclasses

import pytest

from verifactu_core import InvoiceChain, verify_chain
from verifactu_core.exceptions import ChainBrokenError


def _tamper_amount(chain, index, new_total):
    """Forge record `index`: change its amount but keep its old hash."""
    victim = chain[index]
    forged_record = dataclasses.replace(victim.record, total=new_total)
    chain._records[index] = dataclasses.replace(victim, record=forged_record)


def test_altering_a_record_is_detected(make_record):
    chain = InvoiceChain()
    for n in range(1, 6):
        chain.append(make_record(f"{n:04d}", total="100.00"))

    _tamper_amount(chain, index=2, new_total="999.00")

    with pytest.raises(ChainBrokenError) as exc:
        chain.verify()
    assert exc.value.index == 2


def test_locate_tamper_returns_first_broken_index(make_record):
    chain = InvoiceChain()
    for n in range(1, 6):
        chain.append(make_record(f"{n:04d}"))

    _tamper_amount(chain, index=3, new_total="999.00")
    assert chain.locate_tamper() == 3


def test_deleting_a_record_breaks_the_chain(make_record):
    chain = InvoiceChain()
    for n in range(1, 5):
        chain.append(make_record(f"{n:04d}"))

    del chain._records[1]  # silently drop an invoice

    with pytest.raises(ChainBrokenError):
        chain.verify()


def test_reordering_records_breaks_the_chain(make_record):
    chain = InvoiceChain()
    a = chain.append(make_record("0001"))
    b = chain.append(make_record("0002"))
    chain._records[0], chain._records[1] = b, a

    with pytest.raises(ChainBrokenError):
        chain.verify()


def test_intact_chain_after_tamper_attempt_then_revert(make_record):
    chain = InvoiceChain()
    for n in range(1, 4):
        chain.append(make_record(f"{n:04d}", total="50.00"))

    original = chain[1]
    _tamper_amount(chain, 1, "777.00")
    assert chain.locate_tamper() == 1

    chain._records[1] = original  # revert
    chain.verify()  # intact again


def test_genesis_link_tamper_is_detected(make_record):
    chain = InvoiceChain()
    first = chain.append(make_record("0001"))
    import dataclasses as dc

    chain._records[0] = dc.replace(first, previous_hash="a" * 64)
    with pytest.raises(ChainBrokenError) as exc:
        verify_chain(list(chain))
    assert exc.value.index == 0
