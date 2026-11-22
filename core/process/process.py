"""Process model and Process Control Block (PCB) representation for PRIME OS."""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple
from core.process.process_state import ProcessState, validate_transition


@dataclass
class ProcessControlBlock:
    """Process Control Block (PCB) representing operating system process metadata."""
    pid: int
    name: str
    state: ProcessState
    arrival_time: int
    priority: int
    burst_time: int = 1
    program_counter: int = 0
    registers: Dict[str, int] = field(default_factory=lambda: {"R0": 0, "R1": 0, "R2": 0, "R3": 0})
    memory_limit_kb: int = 64
    state_history: List[Tuple[ProcessState, ProcessState, int]] = field(default_factory=list)


class Process:
    """Operating system process encapsulation delegating metadata to its PCB."""

    def __init__(
        self,
        pid: int,
        name: str,
        arrival_time: int = 0,
        priority: int = 1,
        burst_time: int = 1,
        memory_limit_kb: int = 64,
        initial_state: ProcessState = ProcessState.NEW,
    ) -> None:
        self._pcb = ProcessControlBlock(
            pid=pid,
            name=name,
            state=initial_state,
            arrival_time=arrival_time,
            priority=priority,
            burst_time=burst_time,
            program_counter=0,
            registers={"R0": 0, "R1": 0, "R2": 0, "R3": 0},
            memory_limit_kb=memory_limit_kb,
            state_history=[(ProcessState.NEW, initial_state, 0)],
        )

    @property
    def pcb(self) -> ProcessControlBlock:
        """Return the underlying Process Control Block."""
        return self._pcb

    @property
    def pid(self) -> int:
        return self._pcb.pid

    @property
    def name(self) -> str:
        return self._pcb.name

    @property
    def state(self) -> ProcessState:
        return self._pcb.state

    @property
    def arrival_time(self) -> int:
        return self._pcb.arrival_time

    @property
    def priority(self) -> int:
        return self._pcb.priority

    @property
    def burst_time(self) -> int:
        return self._pcb.burst_time

    @property
    def program_counter(self) -> int:
        return self._pcb.program_counter

    @property
    def registers(self) -> Dict[str, int]:
        return self._pcb.registers

    @property
    def memory_limit_kb(self) -> int:
        return self._pcb.memory_limit_kb

    @property
    def state_history(self) -> List[Tuple[ProcessState, ProcessState, int]]:
        return self._pcb.state_history

    def transition_to(self, target_state: ProcessState, tick: int = 0) -> None:
        """Validate and apply a state transition to this process."""
        current = self._pcb.state
        validate_transition(current, target_state)
        self._pcb.state = target_state
        self._pcb.state_history.append((current, target_state, tick))

    def __repr__(self) -> str:
        return f"<Process PID={self.pid} Name='{self.name}' State={self.state.value}>"
