"""Data models for Disk Scheduling simulator in PRIME OS."""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any


class Direction(str, Enum):
    """Initial head movement direction."""
    RIGHT = "right"  # Towards higher cylinder numbers
    LEFT = "left"    # Towards lower cylinder numbers

    @classmethod
    def from_str(cls, s: str) -> "Direction":
        s_clean = s.strip().lower()
        if s_clean in ("right", "up", "high", "increasing", "+", "1"):
            return cls.RIGHT
        if s_clean in ("left", "down", "low", "decreasing", "-", "-1"):
            return cls.LEFT
        raise ValueError(f"Invalid direction '{s}'. Must be 'right' or 'left'.")


class MovementType(str, Enum):
    """Type of disk-head movement segment."""
    SERVICE = "service"                # Normal movement servicing a request
    BOUNDARY = "boundary"              # Movement to cylinder 0 or max_cylinder
    WRAPAROUND = "wraparound"          # Circular jump between boundaries or end requests
    TURNING_POINT = "turning_point"    # Head turnaround without boundary contact


@dataclass
class DiskMovement:
    """A single movement segment in the disk head trajectory."""
    step_number: int                   # 1-indexed step in the execution sequence
    from_cylinder: int                 # Starting cylinder of this movement
    to_cylinder: int                   # Destination cylinder of this movement
    distance: int                      # Cylinders traversed: abs(to - from)
    movement_type: MovementType        # Nature of this movement
    is_service: bool                   # True if a pending request is serviced at to_cylinder
    description: str                   # Human-readable explanation of this segment

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_number": self.step_number,
            "from_cylinder": self.from_cylinder,
            "to_cylinder": self.to_cylinder,
            "distance": self.distance,
            "movement_type": self.movement_type.value,
            "is_service": self.is_service,
            "description": self.description,
        }


@dataclass
class DiskConfig:
    """Configuration for a disk scheduling workload."""
    min_cylinder: int = 0
    max_cylinder: int = 199
    initial_head: int = 53
    requests: List[int] = field(default_factory=lambda: [98, 183, 37, 122, 14, 124, 65, 67])
    direction: Direction = Direction.RIGHT

    @property
    def total_cylinders(self) -> int:
        return self.max_cylinder - self.min_cylinder + 1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "min_cylinder": self.min_cylinder,
            "max_cylinder": self.max_cylinder,
            "initial_head": self.initial_head,
            "requests": list(self.requests),
            "direction": self.direction.value,
        }


@dataclass
class DiskResult:
    """Complete result of a disk scheduling algorithm execution."""
    algorithm_name: str                # e.g. "FCFS", "SSTF", "SCAN", "C-SCAN", "LOOK", "C-LOOK"
    config: DiskConfig                 # Input configuration used
    service_order: List[int]           # Order in which user requests were serviced
    full_path: List[int]               # Complete sequence of head positions (including boundaries/jumps)
    movements: List[DiskMovement]      # Detailed segment-by-segment trace
    total_movement: int                # Total cylinders traversed
    requests_serviced: int             # Number of requests fulfilled
    average_movement: float            # Total movement divided by requests serviced (0.0 if empty)
    final_head: int                    # Terminal cylinder position of the disk head
    direction_used: str                # Initial direction parameter

    def to_dict(self) -> Dict[str, Any]:
        return {
            "algorithm_name": self.algorithm_name,
            "config": self.config.to_dict(),
            "service_order": list(self.service_order),
            "full_path": list(self.full_path),
            "movements": [m.to_dict() for m in self.movements],
            "total_movement": self.total_movement,
            "requests_serviced": self.requests_serviced,
            "average_movement": round(self.average_movement, 2),
            "final_head": self.final_head,
            "direction_used": self.direction_used,
        }
