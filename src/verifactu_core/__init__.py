"""verifactu-core: tamper-evident invoice hash chains for Spain's VeriFactu (RD 1007/2023).

Zero runtime dependencies. Deterministic. Fully typed.

Public API
----------
- InvoiceRecord:   immutable, validated invoice payload
- ChainedRecord:   an InvoiceRecord plus its computed chain hash
- InvoiceChain:    append records, verify integrity, locate tampering
- compute_hash:    pure hash function (record, previous_hash) -> hex digest
- canonicalize:    deterministic canonical string for a record
- GENESIS_HASH:    the previous-hash value of the first record

Exceptions
----------
- VerifactuError (base)
- ValidationError
- ChainBrokenError
"""

from .canonical import canonicalize
from .chain import (
    GENESIS_HASH,
    ChainedRecord,
    InvoiceChain,
    compute_hash,
    verify_chain,
)
from .exceptions import ChainBrokenError, ValidationError, VerifactuError
from .models import InvoiceRecord

__all__ = [
    "InvoiceRecord",
    "ChainedRecord",
    "InvoiceChain",
    "compute_hash",
    "canonicalize",
    "verify_chain",
    "GENESIS_HASH",
    "VerifactuError",
    "ValidationError",
    "ChainBrokenError",
]

__version__ = "0.1.0"
