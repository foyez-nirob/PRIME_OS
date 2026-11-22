"""Process state definitions and transition rules for PRIME OS."""

from enum import Enum
from typing import Dict, Set


class ProcessState(Enum):
    """Approved operating system process states for PRIME OS."""
    NEW = "New"
    READY = "Ready"
    RUNNING = "Running"
    TERMINATED = "Terminated"

    def __str__(self) -> str:
        return self.value


class InvalidStateTransitionError(Exception):
    """Raised when an illegal process state transition is attempted."""
    pass


class ProcessNotFoundError(Exception):
    """Raised when an operation references a nonexistent PID."""
    pass


# Strict allowed state transitions as approved in PRIME OS SRS
ALLOWED_TRANSITIONS: Dict[ProcessState, Set[ProcessState]] = {
    ProcessState.NEW: {ProcessState.READY},
    ProcessState.READY: {ProcessState.RUNNING, ProcessState.TERMINATED},
    ProcessState.RUNNING: {ProcessState.READY, ProcessState.TERMINATED},
    ProcessState.TERMINATED: set(),  # Terminated processes cannot transition
}


def validate_transition(current: ProcessState, target: ProcessState) -> None:
    """Validate whether transitioning from current to target is allowed.

    Raises InvalidStateTransitionError if the transition is prohibited.
    """
    if current == ProcessState.TERMINATED:
        raise InvalidStateTransitionError(
            "A terminated process cannot become active again."
        )

    allowed = ALLOWED_TRANSITIONS.get(current, set())
    if target not in allowed:
        allowed_names = [s.value for s in allowed] or ["None"]
        raise InvalidStateTransitionError(
            f"Cannot transition process from '{current.value}' to '{target.value}'. "
            f"Allowed next states from '{current.value}': {', '.join(allowed_names)}."
        )
