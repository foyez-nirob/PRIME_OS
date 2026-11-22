"""Allocation strategy enumeration for Contiguous Memory Management."""

from enum import Enum


class AllocationStrategy(Enum):
    """Contiguous memory placement strategies."""
    FIRST_FIT = "First-Fit"
    BEST_FIT = "Best-Fit"
    WORST_FIT = "Worst-Fit"

    @classmethod
    def from_string(cls, value: str) -> "AllocationStrategy":
        """Parse string value into AllocationStrategy."""
        for member in cls:
            if member.value.lower() == value.lower() or member.name.lower() == value.lower():
                return member
        raise ValueError(f"Unknown allocation strategy: {value}")
