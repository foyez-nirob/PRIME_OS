"""Data models for Deadlock Avoidance — Banker's Algorithm in PRIME OS."""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class ResourceConfig:
    """Configuration for the Banker's Algorithm resource environment."""
    process_names: List[str]           # e.g. ["P0","P1","P2","P3","P4"]
    resource_names: List[str]          # e.g. ["A","B","C"]
    total: List[int]                   # Total instances of each resource type
    allocation: List[List[int]]        # allocation[i][j] = units of resource j held by Pi
    maximum: List[List[int]]           # maximum[i][j] = max units of resource j Pi may need

    @property
    def num_processes(self) -> int:
        return len(self.process_names)

    @property
    def num_resources(self) -> int:
        return len(self.resource_names)


@dataclass
class SafetyStep:
    """One iteration of the Banker's safety algorithm execution trace."""
    step_number: int               # 1-indexed
    process_name: str              # process selected (or "" if none found)
    work_before: List[int]        # Work vector before this step
    need_checked: List[int]       # Need[i] that was compared against Work
    allocation_added: List[int]   # Allocation[i] added to Work on success
    work_after: List[int]         # Work vector after this step
    can_execute: bool             # True if Need[i] <= Work before
    explanation: str              # Human-readable explanation


@dataclass
class SafetyResult:
    """Result returned by the Banker's safety algorithm."""
    is_safe: bool
    safe_sequence: List[str]           # Ordered list of process names
    final_work: List[int]              # Final Work vector
    steps: List[SafetyStep]           # Step-by-step execution trace
    unfinished_processes: List[str]    # Processes that could not finish (unsafe only)
    explanation: str                   # Overall summary


@dataclass
class RequestResult:
    """Result of a resource request evaluation."""
    approved: bool
    process_name: str
    request: List[int]
    reason: str
    resulting_safe_sequence: List[str]  # Only meaningful when approved=True
    resulting_state: Optional["BankersState"] = None  # New state if approved


@dataclass
class ReleaseResult:
    """Result of a resource release operation."""
    success: bool
    process_name: str
    released: List[int]
    reason: str
    new_available: List[int]
    safety_result: Optional[SafetyResult] = None


@dataclass
class BankersState:
    """Complete snapshot of the Banker's Algorithm state."""
    process_names: List[str]
    resource_names: List[str]
    total: List[int]
    allocation: List[List[int]]
    maximum: List[List[int]]
    need: List[List[int]]
    available: List[int]

    @property
    def num_processes(self) -> int:
        return len(self.process_names)

    @property
    def num_resources(self) -> int:
        return len(self.resource_names)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "process_names": list(self.process_names),
            "resource_names": list(self.resource_names),
            "total": list(self.total),
            "allocation": [list(row) for row in self.allocation],
            "maximum": [list(row) for row in self.maximum],
            "need": [list(row) for row in self.need],
            "available": list(self.available),
        }
