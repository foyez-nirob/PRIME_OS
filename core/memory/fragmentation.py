"""Memory statistics and fragmentation analysis for Contiguous Memory Management."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class MemoryStatistics:
    """Detailed physical memory statistics and fragmentation metrics."""
    total_memory: int
    total_allocated: int
    total_free: int
    free_block_count: int
    allocated_block_count: int
    largest_free_block: int
    memory_utilization: float  # Percentage (0.0 to 100.0)
    free_memory_percentage: float  # Percentage (0.0 to 100.0)
    external_fragmentation: bool = False
    external_fragmentation_message: str = "No external fragmentation detected."
    internal_fragmentation: int = 0
    internal_fragmentation_explanation: str = (
        "Variable-sized dynamic contiguous partitioning splits blocks to exact requested sizes, "
        "resulting in 0 internal fragmentation by definition."
    )

    def to_dict(self) -> dict:
        """Convert statistics to dictionary."""
        return {
            "total_memory": self.total_memory,
            "total_allocated": self.total_allocated,
            "total_free": self.total_free,
            "free_block_count": self.free_block_count,
            "allocated_block_count": self.allocated_block_count,
            "largest_free_block": self.largest_free_block,
            "memory_utilization": round(self.memory_utilization, 2),
            "free_memory_percentage": round(self.free_memory_percentage, 2),
            "external_fragmentation": self.external_fragmentation,
            "external_fragmentation_message": self.external_fragmentation_message,
            "internal_fragmentation": self.internal_fragmentation,
            "internal_fragmentation_explanation": self.internal_fragmentation_explanation,
        }
