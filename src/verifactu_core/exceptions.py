"""Exception hierarchy for verifactu-core.

The library fails closed: any integrity or validation problem raises,
never returns a silently-wrong value.
"""

from __future__ import annotations


class VerifactuError(Exception):
    """Base class for every error raised by verifactu-core."""


class ValidationError(VerifactuError):
    """An InvoiceRecord field is missing, malformed or out of range."""


class ChainBrokenError(VerifactuError):
    """The hash chain is inconsistent.

    Attributes
    ----------
    index:
        Zero-based position of the first record whose stored hash does
        not match the recomputed hash. ``-1`` if the break is in the
        genesis link.
    """

    def __init__(self, message: str, index: int) -> None:
        super().__init__(message)
        self.index = index

    def __str__(self) -> str:  # pragma: no cover - trivial
        return f"{super().__str__()} (record index {self.index})"
