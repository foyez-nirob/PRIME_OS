"""Process Management module for PRIME OS.

Exports Process, ProcessControlBlock, ProcessState, and ProcessManager.
"""

from core.process.process_state import (
    ProcessState,
    ALLOWED_TRANSITIONS,
    InvalidStateTransitionError,
    ProcessNotFoundError,
)
from core.process.process import Process, ProcessControlBlock
from core.process.process_manager import ProcessManager

__all__ = [
    "Process",
    "ProcessControlBlock",
    "ProcessState",
    "ProcessManager",
    "ALLOWED_TRANSITIONS",
    "InvalidStateTransitionError",
    "ProcessNotFoundError",
]
