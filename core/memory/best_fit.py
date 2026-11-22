"""Best-Fit contiguous memory allocation algorithm."""

from typing import List, Optional
from core.memory.memory_block import MemoryBlock


def find_best_fit(blocks: List[MemoryBlock], requested_size: int) -> Optional[int]:
    """Find the smallest free block that can satisfy requested_size.
    
    In case of ties (identical sizes), uses deterministic lowest address order.
    
    Args:
        blocks: List of contiguous MemoryBlocks sorted by start_address.
        requested_size: Size in units to allocate.
        
    Returns:
        Index of chosen MemoryBlock in `blocks`, or None if no suitable block exists.
    """
    if requested_size <= 0:
        raise ValueError(f"Requested size must be positive, got {requested_size}")

    best_idx: Optional[int] = None
    min_size: Optional[int] = None

    for idx, block in enumerate(blocks):
        if block.is_free and block.size >= requested_size:
            if min_size is None or block.size < min_size:
                min_size = block.size
                best_idx = idx

    return best_idx
