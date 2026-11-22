"""Memory block representation for Contiguous Memory Management."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class MemoryBlock:
    """Represents a contiguous block of physical memory.
    
    Memory blocks use half-open intervals: [start_address, end_address).
    """
    start_address: int
    size: int
    is_allocated: bool = False
    allocation_id: Optional[str] = None
    process_id: Optional[int] = None
    name: str = ""

    def __post_init__(self) -> None:
        if self.start_address < 0:
            raise ValueError(f"start_address must be non-negative, got {self.start_address}")
        if self.size <= 0:
            raise ValueError(f"size must be positive, got {self.size}")

    @property
    def end_address(self) -> int:
        """Derive the ending address of the block: [start, end)."""
        return self.start_address + self.size

    @property
    def is_free(self) -> bool:
        """Check if the block is currently free."""
        return not self.is_allocated

    def to_dict(self) -> dict:
        """Serialize memory block metadata."""
        return {
            "start_address": self.start_address,
            "end_address": self.end_address,
            "size": self.size,
            "is_allocated": self.is_allocated,
            "allocation_id": self.allocation_id,
            "process_id": self.process_id,
            "name": self.name,
        }

    def clone(self) -> "MemoryBlock":
        """Create an exact independent copy of this memory block."""
        return MemoryBlock(
            start_address=self.start_address,
            size=self.size,
            is_allocated=self.is_allocated,
            allocation_id=self.allocation_id,
            process_id=self.process_id,
            name=self.name,
        )
