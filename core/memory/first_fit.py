"""First-Fit contiguous memory allocation algorithm."""

from typing import List, Optional
from core.memory.memory_block import MemoryBlock


def find_first_fit(blocks: List[MemoryBlock], requested_size: int) -> Optional[int]:
    """Find the first free block in address order that satisfies requested_size.
    
    Args:
        blocks: List of contiguous MemoryBlocks sorted by start_address.
        requested_size: Size in units to allocate.
        
    Returns:
        Index of chosen MemoryBlock in `blocks`, or None if no suitable block exists.
    """
    if requested_size <= 0:
        raise ValueError(f"Requested size must be positive, got {requested_size}")

    for idx, block in enumerate(blocks):
        if block.is_free and block.size >= requested_size:
            return idx
    return None
