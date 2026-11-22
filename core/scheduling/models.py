"""Data models and result structures for CPU Scheduling in PRIME OS."""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class SchedulingAlgorithm(Enum):
    """Supported CPU scheduling algorithms."""
    FCFS = "First-Come, First-Served"
    SJF = "Shortest Job First (Non-preemptive)"
    ROUND_ROBIN = "Round Robin"

    def __str__(self) -> str:
        return self.value


@dataclass
class GanttBlock:
    """Represents a single continuous interval of CPU execution or idle time."""
    pid: Optional[int]
    process_name: str
    start_time: int
    end_time: int
    is_idle: bool = False

    @property
    def duration(self) -> int:
        return self.end_time - self.start_time

    def __repr__(self) -> str:
        label = "IDLE" if self.is_idle else f"P{self.pid}:{self.process_name}"
        return f"[{self.start_time} - {self.end_time}: {label}]"


@dataclass
class ProcessMetrics:
    """Computed scheduling metrics for a single process."""
    pid: int
    name: str
    arrival_time: int
    burst_time: int
    priority: int
    completion_time: int
    turnaround_time: int  # Completion - Arrival
    waiting_time: int     # Turnaround - Burst
    response_time: int    # First Run Time - Arrival


@dataclass
class SchedulingResult:
    """Complete results and performance metrics of a CPU scheduling simulation."""
    algorithm: SchedulingAlgorithm
    gantt_chart: List[GanttBlock]
    process_metrics: List[ProcessMetrics]
    total_time: int
    idle_time: int
    cpu_utilization_percent: float
    avg_waiting_time: float
    avg_turnaround_time: float
    avg_response_time: float
    throughput: float  # processes completed per unit time
    time_quantum: Optional[int] = None


@dataclass
class ScheduleStepState:
    """Snapshot of simulation state at a discrete point in time for interactive stepping."""
    current_time: int
    running_process_pid: Optional[int]
    running_process_name: str
    ready_queue_pids: List[int]
    completed_pids: List[int]
    gantt_so_far: List[GanttBlock]
    is_idle: bool = False
