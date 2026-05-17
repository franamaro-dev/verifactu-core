"""The hash chain: build, append, verify, locate tampering.

Design notes
------------
* The chain link is ``sha256(prev_hash + RS + canonical(record))``
  where ``RS`` is the ASCII Record Separator (0x1E). Binding the
  previous hash *into* the digest is what makes the structure
  tamper-evident: altering record N invalidates every record from N
  onward, and the break is localizable.
* ``GENESIS_HASH`` is 64 zeros - a fixed, well-known anchor so the first
  record's link is still a function of a previous hash.
* Verification recomputes the whole chain; it never trusts a stored
  hash. It fails closed with the index of the first divergence.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from .canonical import canonicalize
from .exceptions import ChainBrokenError
from .models import InvoiceRecord

GENESIS_HASH = "0" * 64
_RS = b"\x1e"  # ASCII Record Separator


def compute_hash(record: InvoiceRecord, previous_hash: str) -> str:
    """Pure chain-link function: ``(record, previous_hash) -> hex digest``."""
    if len(previous_hash) != 64 or any(c not in "0123456789abcdef" for c in previous_hash):
        raise ChainBrokenError(
            f"previous_hash is not a 64-char lowercase hex digest: {previous_hash!r}",
            index=-1,
        )
    payload = previous_hash.encode("ascii") + _RS + canonicalize(record).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True, slots=True)
class ChainedRecord:
    """An invoice plus its position and computed chain hash."""

    index: int
    record: InvoiceRecord
    previous_hash: str
    hash: str


class InvoiceChain:
    """An append-only, verifiable sequence of invoices.

    Example
    -------
    >>> chain = InvoiceChain()
    >>> chained = chain.append(record)        # doctest: +SKIP
    >>> chain.verify()                        # raises if tampered
    """

    def __init__(self) -> None:
        self._records: list[ChainedRecord] = []

    def __len__(self) -> int:
        return len(self._records)

    def __iter__(self):
        return iter(self._records)

    def __getitem__(self, idx: int) -> ChainedRecord:
        return self._records[idx]

    @property
    def head_hash(self) -> str:
        """Hash of the last record, or ``GENESIS_HASH`` if empty."""
        return self._records[-1].hash if self._records else GENESIS_HASH

    def append(self, record: InvoiceRecord) -> ChainedRecord:
        """Append ``record``, returning its :class:`ChainedRecord`."""
        prev = self.head_hash
        digest = compute_hash(record, prev)
        chained = ChainedRecord(
            index=len(self._records),
            record=record,
            previous_hash=prev,
            hash=digest,
        )
        self._records.append(chained)
        return chained

    def verify(self) -> None:
        """Recompute the whole chain; raise :class:`ChainBrokenError`
        at the first inconsistency. Returns ``None`` if intact."""
        verify_chain(self._records)

    def locate_tamper(self) -> int | None:
        """Return the index of the first broken record, or ``None``."""
        try:
            self.verify()
        except ChainBrokenError as exc:
            return exc.index
        return None


def verify_chain(records: list[ChainedRecord]) -> None:
    """Stateless verification of an externally stored chain."""
    expected_prev = GENESIS_HASH
    for position, chained in enumerate(records):
        if chained.index != position:
            raise ChainBrokenError(
                f"record index {chained.index} out of order at position {position}",
                index=position,
            )
        if chained.previous_hash != expected_prev:
            raise ChainBrokenError(
                "previous_hash does not match the prior record's hash",
                index=position,
            )
        recomputed = compute_hash(chained.record, expected_prev)
        if recomputed != chained.hash:
            raise ChainBrokenError(
                "stored hash does not match recomputed hash (record altered)",
                index=position,
            )
        expected_prev = chained.hash
