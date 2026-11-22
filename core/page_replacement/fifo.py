"""First-In, First-Out (FIFO) page replacement algorithm implementation."""

from collections import deque
from typing import List, Optional
from core.page_replacement.models import (
    PageReplacementAlgorithm, PageAccessStep, PageReplacementResult
)


def run_fifo(reference_sequence: List[int], frame_count: int) -> PageReplacementResult:
    """Execute First-In, First-Out (FIFO) page replacement simulation.
    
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
            algorithm=PageReplacementAlgorithm.FIFO,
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
    # FIFO queue stores frame indices in order of arrival/loading into memory
    fifo_frame_queue: deque = deque()
    steps: List[PageAccessStep] = []
    hits = 0
    faults = 0
    replacements = 0

    for step_num, page in enumerate(reference_sequence, start=1):
        if page in frames:
            # Page Hit! FIFO queue is NOT modified.
            hit_frame_idx = frames.index(page)
            hits += 1
            steps.append(
                PageAccessStep(
                    step_number=step_num,
                    page=page,
                    frames_after=list(frames),
                    is_hit=True,
                    victim_page=None,
                    frame_index=hit_frame_idx,
                    summary=f"Page {page} Hit in Frame {hit_frame_idx}.",
                )
            )
        else:
            # Page Fault!
            faults += 1
            # Check for free frame
            if None in frames:
                free_idx = frames.index(None)
                frames[free_idx] = page
                fifo_frame_queue.append(free_idx)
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
                # Replace oldest loaded frame
                victim_frame_idx = fifo_frame_queue.popleft()
                victim_page = frames[victim_frame_idx]
                frames[victim_frame_idx] = page
                fifo_frame_queue.append(victim_frame_idx)
                replacements += 1
                steps.append(
                    PageAccessStep(
                        step_number=step_num,
                        page=page,
                        frames_after=list(frames),
                        is_hit=False,
                        victim_page=victim_page,
                        frame_index=victim_frame_idx,
                        summary=f"Page {page} Fault: replaced Page {victim_page} in Frame {victim_frame_idx}.",
                    )
                )

    hit_ratio = (hits / total_refs) * 100.0
    fault_ratio = (faults / total_refs) * 100.0

    return PageReplacementResult(
        algorithm=PageReplacementAlgorithm.FIFO,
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
