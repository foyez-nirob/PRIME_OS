"""Process Manager responsible for process collection and lifecycle transitions."""

from typing import Dict, List, Optional
from core.process.process import Process
from core.process.process_state import (
    ProcessState, ProcessNotFoundError, InvalidStateTransitionError
)


class ProcessManager:
    """Manages creation, state transitions, inspection, and termination of simulated processes."""

    def __init__(self) -> None:
        self._processes: Dict[int, Process] = {}
        self._next_pid: int = 1

    def create_process(
        self,
        name: str,
        arrival_time: int = 0,
        priority: int = 1,
        burst_time: int = 1,
        memory_limit_kb: int = 64,
    ) -> Process:
        """Create a new process with validated inputs and assign a unique PID.

        The created process always begins in the NEW state.
        """
        # Validate name
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Process name must be a non-empty string.")

        # Validate arrival time
        if not isinstance(arrival_time, int) or arrival_time < 0:
            raise ValueError("Arrival time must be an integer greater than or equal to 0.")

        # Validate priority
        if not isinstance(priority, int) or priority < 1:
            raise ValueError("Priority must be an integer greater than or equal to 1.")

        # Validate burst time
        if not isinstance(burst_time, int) or burst_time < 1:
            raise ValueError("Burst time must be an integer greater than or equal to 1.")

        # Validate memory limit
        if not isinstance(memory_limit_kb, int) or memory_limit_kb <= 0:
            raise ValueError("Memory limit must be an integer greater than 0.")

        pid = self._next_pid
        self._next_pid += 1

        process = Process(
            pid=pid,
            name=name.strip(),
            arrival_time=arrival_time,
            priority=priority,
            burst_time=burst_time,
            memory_limit_kb=memory_limit_kb,
            initial_state=ProcessState.NEW,
        )
        self._processes[pid] = process
        return process

    def get_process(self, pid: int) -> Optional[Process]:
        """Retrieve a process by its PID, or return None if not found."""
        if not isinstance(pid, int):
            return None
        return self._processes.get(pid)

    def get_process_or_raise(self, pid: int) -> Process:
        """Retrieve a process by its PID, or raise ProcessNotFoundError."""
        process = self.get_process(pid)
        if process is None:
            raise ProcessNotFoundError(f"Process with PID {pid} not found.")
        return process

    def get_all_processes(self) -> List[Process]:
        """Return a list of all processes in creation order."""
        return list(self._processes.values())

    def get_processes_by_state(self, state: ProcessState) -> List[Process]:
        """Filter and return processes currently in the specified state."""
        return [p for p in self._processes.values() if p.state == state]

    def transition_process(
        self, pid: int, target_state: ProcessState, tick: int = 0
    ) -> Process:
        """Transition the specified process to target_state after validation."""
        process = self.get_process_or_raise(pid)
        process.transition_to(target_state, tick=tick)
        return process

    def terminate_process(self, pid: int, tick: int = 0) -> Process:
        """Terminate an active process (eligible from Ready or Running states)."""
        return self.transition_process(pid, ProcessState.TERMINATED, tick=tick)

    def get_summary_counts(self) -> Dict[str, int]:
        """Return counts of processes grouped by state and total."""
        return {
            "total": len(self._processes),
            "new": len(self.get_processes_by_state(ProcessState.NEW)),
            "ready": len(self.get_processes_by_state(ProcessState.READY)),
            "running": len(self.get_processes_by_state(ProcessState.RUNNING)),
            "terminated": len(self.get_processes_by_state(ProcessState.TERMINATED)),
        }

    def reset(self) -> None:
        """Reset the manager state and PID generator."""
        self._processes.clear()
        self._next_pid = 1
