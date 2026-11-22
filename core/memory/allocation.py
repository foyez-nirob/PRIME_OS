"""Allocation data models and comparison structures for Contiguous Memory Management."""

from dataclasses import dataclass, field
from typing import Optional, List
from core.memory.allocation_strategy import AllocationStrategy


class MemoryAllocationError(Exception):
    """Base exception for contiguous memory allocation errors."""
    pass


class InsufficientMemoryError(MemoryAllocationError):
    """Raised when total free memory is strictly less than requested size."""
    pass


class ExternalFragmentationError(MemoryAllocationError):
    """Raised when total free memory is sufficient but no single block is large enough."""
    pass


@dataclass
class AllocationRequest:
    """Represents a request to allocate contiguous physical memory."""
    allocation_id: str
    size: int
    name: str = ""
    process_id: Optional[int] = None
    strategy: AllocationStrategy = AllocationStrategy.FIRST_FIT

    def __post_init__(self) -> None:
        if not self.allocation_id or not str(self.allocation_id).strip():
            raise ValueError("Allocation identifier cannot be empty.")
        if self.size <= 0:
            raise ValueError(f"Requested size must be positive, got {self.size}.")
        if not self.name:
            self.name = str(self.allocation_id)


@dataclass
class AllocationOperation:
    """Historical record of an allocation or deallocation event."""
    step: int
    operation_type: str  # "ALLOCATE", "DEALLOCATE", "RESET", "CONFIG"
    allocation_id: str
    size: int
    address: Optional[int] = None
    strategy: Optional[str] = None
    success: bool = True
    message: str = ""


@dataclass
class StrategyComparisonResult:
    """Results from evaluating a single allocation strategy on a test workload."""
    strategy: AllocationStrategy
    succeeded_requests: List[str] = field(default_factory=list)
    failed_requests: List[str] = field(default_factory=list)
    failure_reasons: dict = field(default_factory=dict)
    final_allocated: int = 0
    final_free: int = 0
    largest_free_block: int = 0
    free_block_count: int = 0
    external_fragmentation: bool = False
    blocks_summary: List[dict] = field(default_factory=list)
