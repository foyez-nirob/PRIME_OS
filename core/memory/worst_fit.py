"""Worst-Fit contiguous memory allocation algorithm."""

from typing import List, Optional
from core.memory.memory_block import MemoryBlock


def find_worst_fit(blocks: List[MemoryBlock], requested_size: int) -> Optional[int]:
    """Find the largest free block that can satisfy requested_size.
    
    In case of ties (identical sizes), uses deterministic lowest address order.
    
    Args:
        blocks: List of contiguous MemoryBlocks sorted by start_address.
        requested_size: Size in units to allocate.
        
    Returns:
        Index of chosen MemoryBlock in `blocks`, or None if no suitable block exists.
    """
    if requested_size <= 0:
        raise ValueError(f"Requested size must be positive, got {requested_size}")

    worst_idx: Optional[int] = None
    max_size: Optional[int] = None

    for idx, block in enumerate(blocks):
        if block.is_free and block.size >= requested_size:
            if max_size is None or block.size > max_size:
                max_size = block.size
                worst_idx = idx

    return worst_idx
