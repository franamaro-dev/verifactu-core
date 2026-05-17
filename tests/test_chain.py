from __future__ import annotations

import pytest

from verifactu_core import (
    GENESIS_HASH,
    InvoiceChain,
    compute_hash,
    verify_chain,
)
from verifactu_core.exceptions import ChainBrokenError


def test_empty_chain_head_is_genesis():
    chain = InvoiceChain()
    assert chain.head_hash == GENESIS_HASH
    assert len(chain) == 0


def test_append_links_to_previous(make_record):
    chain = InvoiceChain()
    r1 = chain.append(make_record("0001"))
    r2 = chain.append(make_record("0002"))

    assert r1.previous_hash == GENESIS_HASH
    assert r2.previous_hash == r1.hash
    assert chain.head_hash == r2.hash
    assert len(chain) == 2


def test_hash_is_sha256_hex(make_record):
    chain = InvoiceChain()
    r1 = chain.append(make_record("0001"))
    assert len(r1.hash) == 64
    assert all(c in "0123456789abcdef" for c in r1.hash)


def test_intact_chain_verifies(make_record):
    chain = InvoiceChain()
    for n in range(1, 6):
        chain.append(make_record(f"{n:04d}"))
    chain.verify()  # must not raise
    assert chain.locate_tamper() is None


def test_compute_hash_is_pure(make_record):
    rec = make_record("0001")
    h1 = compute_hash(rec, GENESIS_HASH)
    h2 = compute_hash(rec, GENESIS_HASH)
    assert h1 == h2


def test_different_record_different_hash(make_record):
    a = compute_hash(make_record("0001", total="100.00"), GENESIS_HASH)
    b = compute_hash(make_record("0001", total="100.01"), GENESIS_HASH)
    assert a != b


def test_same_record_different_prev_different_hash(make_record):
    rec = make_record("0001")
    a = compute_hash(rec, GENESIS_HASH)
    b = compute_hash(rec, "f" * 64)
    assert a != b


def test_compute_hash_rejects_bad_previous(make_record):
    with pytest.raises(ChainBrokenError):
        compute_hash(make_record("0001"), "not-a-hash")


def test_verify_chain_stateless(make_record):
    chain = InvoiceChain()
    chain.append(make_record("0001"))
    chain.append(make_record("0002"))
    verify_chain(list(chain))  # must not raise
