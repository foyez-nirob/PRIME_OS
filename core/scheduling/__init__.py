"""CPU Scheduling module for PRIME OS.

Implements FCFS, Non-preemptive SJF, and Round Robin scheduling algorithms,
along with metrics calculation and timeline simulation stepping.
"""

from core.scheduling.models import (
    SchedulingAlgorithm,
    GanttBlock,
    ProcessMetrics,
    SchedulingResult,
    ScheduleStepState,
)
from core.scheduling.fcfs import schedule_fcfs
from core.scheduling.sjf import schedule_sjf
from core.scheduling.round_robin import schedule_round_robin
from core.scheduling.scheduler import CPUScheduler

__all__ = [
    "SchedulingAlgorithm",
    "GanttBlock",
    "ProcessMetrics",
    "SchedulingResult",
    "ScheduleStepState",
    "schedule_fcfs",
    "schedule_sjf",
    "schedule_round_robin",
    "CPUScheduler",
]
