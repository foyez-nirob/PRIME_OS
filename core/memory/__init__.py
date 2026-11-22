"""Contiguous Memory Management module for PRIME OS.

Implements First-Fit, Best-Fit, and Worst-Fit allocation strategies,
memory block splitting, deallocation with block coalescing, and fragmentation analytics.
"""

from core.memory.memory_block import MemoryBlock
from core.memory.allocation_strategy import AllocationStrategy
from core.memory.fragmentation import MemoryStatistics
from core.memory.allocation import (
    AllocationRequest,
    AllocationOperation,
    MemoryAllocationError,
    InsufficientMemoryError,
    ExternalFragmentationError,
    StrategyComparisonResult,
)
from core.memory.first_fit import find_first_fit
from core.memory.best_fit import find_best_fit
from core.memory.worst_fit import find_worst_fit
from core.memory.memory_manager import MemoryManager

__all__ = [
    "MemoryBlock",
    "AllocationStrategy",
    "MemoryStatistics",
    "AllocationRequest",
    "AllocationOperation",
    "MemoryAllocationError",
    "InsufficientMemoryError",
    "ExternalFragmentationError",
    "StrategyComparisonResult",
    "find_first_fit",
    "find_best_fit",
    "find_worst_fit",
    "MemoryManager",
]
