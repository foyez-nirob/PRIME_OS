"""Page Replacement simulation manager and coordinator."""

import re
from typing import List, Dict, Tuple
from core.page_replacement.models import (
    PageReplacementAlgorithm, PageReplacementResult
)
from core.page_replacement.fifo import run_fifo
from core.page_replacement.lru import run_lru


class PageReplacementManager:
    """Coordinates page replacement algorithm execution, input parsing, and comparison."""

    DEFAULT_SAMPLE_SEQUENCE = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2]

    @staticmethod
    def parse_reference_sequence(raw_input: str) -> List[int]:
        """Parse comma-, whitespace-, or semicolon-delimited page reference string.
        
        Examples:
            "7, 0, 1, 2, 0, 3" -> [7, 0, 1, 2, 0, 3]
            "7 0 1 2 0 3" -> [7, 0, 1, 2, 0, 3]
            
        Raises:
            ValueError: If input contains negative numbers, non-integers, or invalid characters.
        """
        if not raw_input or not raw_input.strip():
            return []

        # Split by comma, semicolon, or whitespace
        tokens = re.split(r"[,;\s]+", raw_input.strip())
        pages: List[int] = []

        for token in tokens:
            if not token:
                continue
            try:
                val = int(token)
            except ValueError:
                raise ValueError(f"Invalid page reference token '{token}'. Only non-negative integers are allowed.")
            if val < 0:
                raise ValueError(f"Page reference cannot be negative, got {val}")
            pages.append(val)

        return pages

    @staticmethod
    def run_simulation(
        algorithm: PageReplacementAlgorithm,
        reference_sequence: List[int],
        frame_count: int
    ) -> PageReplacementResult:
        """Execute selected page replacement algorithm on the reference sequence."""
        if algorithm == PageReplacementAlgorithm.FIFO:
            return run_fifo(reference_sequence, frame_count)
        elif algorithm == PageReplacementAlgorithm.LRU:
            return run_lru(reference_sequence, frame_count)
        else:
            raise ValueError(f"Unsupported page replacement algorithm: {algorithm}")

    @staticmethod
    def compare_algorithms(
        reference_sequence: List[int],
        frame_count: int
    ) -> Dict[PageReplacementAlgorithm, PageReplacementResult]:
        """Execute both FIFO and LRU on identical inputs and return comparative results."""
        return {
            PageReplacementAlgorithm.FIFO: run_fifo(reference_sequence, frame_count),
            PageReplacementAlgorithm.LRU: run_lru(reference_sequence, frame_count),
        }
