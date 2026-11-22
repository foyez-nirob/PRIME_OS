"""Virtual Memory & Page Replacement module for PRIME OS.

Implements FIFO and LRU page replacement algorithms with configurable page frames,
hit/fault/replacement analytics, and step-by-step frame state snapshots.
"""

from core.page_replacement.models import (
    PageReplacementAlgorithm,
    PageAccessStep,
    PageReplacementResult,
)
from core.page_replacement.fifo import run_fifo
from core.page_replacement.lru import run_lru
from core.page_replacement.page_replacement_manager import PageReplacementManager

__all__ = [
    "PageReplacementAlgorithm",
    "PageAccessStep",
    "PageReplacementResult",
    "run_fifo",
    "run_lru",
    "PageReplacementManager",
]
