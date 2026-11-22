"""Data models for Virtual Memory and Page Replacement algorithms."""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any


class PageReplacementAlgorithm(Enum):
    """Supported page replacement algorithms."""
    FIFO = "FIFO"
    LRU = "LRU"

    @classmethod
    def from_string(cls, value: str) -> "PageReplacementAlgorithm":
        """Parse string to PageReplacementAlgorithm enum."""
        for member in cls:
            if member.value.lower() == value.lower() or member.name.lower() == value.lower():
                return member
        raise ValueError(f"Unknown page replacement algorithm: {value}")


@dataclass
class PageAccessStep:
    """State of virtual memory frames after accessing a single page reference."""
    step_number: int  # 1-indexed step
    page: int
    frames_after: List[Optional[int]]  # Snapshot of frames after access [F0, F1, ...]
    is_hit: bool
    victim_page: Optional[int] = None
    frame_index: int = 0  # Frame where page was placed or found
    summary: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Serialize step metadata."""
        return {
            "step_number": self.step_number,
            "page": self.page,
            "frames_after": list(self.frames_after),
            "is_hit": self.is_hit,
            "victim_page": self.victim_page,
            "frame_index": self.frame_index,
            "summary": self.summary,
        }


@dataclass
class PageReplacementResult:
    """Complete structured result for a page replacement execution."""
    algorithm: PageReplacementAlgorithm
    reference_sequence: List[int]
    frame_count: int
    steps: List[PageAccessStep] = field(default_factory=list)
    total_references: int = 0
    total_hits: int = 0
    total_faults: int = 0
    hit_ratio: float = 0.0  # Percentage 0.0 to 100.0
    fault_ratio: float = 0.0  # Percentage 0.0 to 100.0
    total_replacements: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Serialize result summary."""
        return {
            "algorithm": self.algorithm.value,
            "reference_sequence": list(self.reference_sequence),
            "frame_count": self.frame_count,
            "total_references": self.total_references,
            "total_hits": self.total_hits,
            "total_faults": self.total_faults,
            "hit_ratio": round(self.hit_ratio, 2),
            "fault_ratio": round(self.fault_ratio, 2),
            "total_replacements": self.total_replacements,
            "steps": [s.to_dict() for s in self.steps],
        }
