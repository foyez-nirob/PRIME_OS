"""Least Recently Used (LRU) page replacement algorithm implementation."""

from typing import List, Optional, Dict
from core.page_replacement.models import (
    PageReplacementAlgorithm, PageAccessStep, PageReplacementResult
)


def run_lru(reference_sequence: List[int], frame_count: int) -> PageReplacementResult:
    """Execute Least Recently Used (LRU) page replacement simulation.
    
    Args:
        reference_sequence: Sequence of referenced page numbers.
        frame_count: Number of physical memory page frames (>= 1).
        
    Returns:
        Structured PageReplacementResult with cycle-by-cycle steps and metrics.
        
    Raises:
        ValueError: If frame_count < 1 or page numbers are negative.
    """
    if frame_count < 1:
        raise ValueError(f"Frame count must be at least 1, got {frame_count}")

    for idx, page in enumerate(reference_sequence):
        if not isinstance(page, int) or page < 0:
            raise ValueError(f"Page at index {idx} must be a non-negative integer, got {page}")

    total_refs = len(reference_sequence)
    if total_refs == 0:
        return PageReplacementResult(
            algorithm=PageReplacementAlgorithm.LRU,
            reference_sequence=[],
            frame_count=frame_count,
            steps=[],
            total_references=0,
            total_hits=0,
            total_faults=0,
            hit_ratio=0.0,
            fault_ratio=0.0,
            total_replacements=0,
        )

    frames: List[Optional[int]] = [None] * frame_count
    # Map frame index to the step number when it was last referenced
    last_accessed: Dict[int, int] = {}
    steps: List[PageAccessStep] = []
    hits = 0
    faults = 0
    replacements = 0

    for step_num, page in enumerate(reference_sequence, start=1):
        if page in frames:
            # Page Hit! Update recent access timestamp for this frame
            hit_frame_idx = frames.index(page)
            last_accessed[hit_frame_idx] = step_num
            hits += 1
            steps.append(
                PageAccessStep(
                    step_number=step_num,
                    page=page,
                    frames_after=list(frames),
                    is_hit=True,
                    victim_page=None,
                    frame_index=hit_frame_idx,
                    summary=f"Page {page} Hit in Frame {hit_frame_idx} (Recency updated).",
                )
            )
        else:
            # Page Fault!
            faults += 1
            # Check for free frame
            if None in frames:
                free_idx = frames.index(None)
                frames[free_idx] = page
                last_accessed[free_idx] = step_num
                steps.append(
                    PageAccessStep(
                        step_number=step_num,
                        page=page,
                        frames_after=list(frames),
                        is_hit=False,
                        victim_page=None,
                        frame_index=free_idx,
                        summary=f"Page {page} Fault: loaded into empty Frame {free_idx}.",
                    )
                )
            else:
                # Evict frame with the minimum last_accessed timestamp
                victim_frame_idx = min(last_accessed.keys(), key=lambda idx: last_accessed[idx])
                victim_page = frames[victim_frame_idx]
                frames[victim_frame_idx] = page
                last_accessed[victim_frame_idx] = step_num
                replacements += 1
                steps.append(
                    PageAccessStep(
                        step_number=step_num,
                        page=page,
                        frames_after=list(frames),
                        is_hit=False,
                        victim_page=victim_page,
                        frame_index=victim_frame_idx,
                        summary=f"Page {page} Fault: replaced least recently used Page {victim_page} in Frame {victim_frame_idx}.",
                    )
                )

    hit_ratio = (hits / total_refs) * 100.0
    fault_ratio = (faults / total_refs) * 100.0

    return PageReplacementResult(
        algorithm=PageReplacementAlgorithm.LRU,
        reference_sequence=list(reference_sequence),
        frame_count=frame_count,
        steps=steps,
        total_references=total_refs,
        total_hits=hits,
        total_faults=faults,
        hit_ratio=hit_ratio,
        fault_ratio=fault_ratio,
        total_replacements=replacements,
    )
