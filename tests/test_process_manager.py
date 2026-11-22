"""Automated unit tests for PRIME OS Process Management module."""

import unittest
from core.process.process_state import (
    ProcessState, InvalidStateTransitionError, ProcessNotFoundError
)
from core.process.process import Process, ProcessControlBlock
from core.process.process_manager import ProcessManager


class TestProcessManagement(unittest.TestCase):
    """Test suite covering the 15 required core process management test cases."""

    def setUp(self) -> None:
        self.manager = ProcessManager()

    # 1. Creating a process
    def test_01_create_process(self) -> None:
        """Verify process creation with valid inputs and PCB metadata."""
        proc = self.manager.create_process(
            name="Browser", arrival_time=2, priority=3, memory_limit_kb=128
        )
        self.assertIsInstance(proc, Process)
        self.assertEqual(proc.name, "Browser")
        self.assertEqual(proc.arrival_time, 2)
        self.assertEqual(proc.priority, 3)
        self.assertEqual(proc.memory_limit_kb, 128)
        self.assertIsInstance(proc.pcb, ProcessControlBlock)
        self.assertEqual(proc.pcb.pid, proc.pid)

    # 2. Unique PID generation
    def test_02_unique_pid_generation(self) -> None:
        """Verify that every created process receives a unique, incrementing PID."""
        p1 = self.manager.create_process("Process-1")
        p2 = self.manager.create_process("Process-2")
        p3 = self.manager.create_process("Process-3")

        pids = [p1.pid, p2.pid, p3.pid]
        self.assertEqual(len(pids), len(set(pids)), "PIDs must be strictly unique")
        self.assertEqual(pids, [1, 2, 3], "PIDs should increment from 1")

    # 3. Initial state is New
    def test_03_initial_state_is_new(self) -> None:
        """Verify that newly created processes always initialize in the NEW state."""
        proc = self.manager.create_process("Init-Task")
        self.assertEqual(proc.state, ProcessState.NEW)
        self.assertEqual(proc.pcb.state, ProcessState.NEW)

    # 4. Retrieving a process by PID
    def test_04_retrieve_process_by_pid(self) -> None:
        """Verify retrieving a process by PID via get_process and get_process_or_raise."""
        created = self.manager.create_process("Target-Process")
        retrieved = self.manager.get_process(created.pid)
        self.assertIsNotNone(retrieved)
        assert retrieved is not None
        self.assertEqual(retrieved.pid, created.pid)
        self.assertEqual(retrieved.name, "Target-Process")

        # get_process_or_raise
        direct = self.manager.get_process_or_raise(created.pid)
        self.assertEqual(direct.pid, created.pid)

    # 5. Listing all processes
    def test_05_list_all_processes(self) -> None:
        """Verify retrieving the complete list of processes."""
        self.assertEqual(len(self.manager.get_all_processes()), 0)
        self.manager.create_process("Proc-A")
        self.manager.create_process("Proc-B")
        self.manager.create_process("Proc-C")

        all_procs = self.manager.get_all_processes()
        self.assertEqual(len(all_procs), 3)
        self.assertEqual([p.name for p in all_procs], ["Proc-A", "Proc-B", "Proc-C"])

    # 6. Filtering processes by state
    def test_06_filter_processes_by_state(self) -> None:
        """Verify filtering processes by state accurately groups processes."""
        p1 = self.manager.create_process("Proc-1")
        p2 = self.manager.create_process("Proc-2")
        p3 = self.manager.create_process("Proc-3")

        # p1 remains NEW
        # p2 transitions NEW -> READY
        self.manager.transition_process(p2.pid, ProcessState.READY)
        # p3 transitions NEW -> READY -> RUNNING
        self.manager.transition_process(p3.pid, ProcessState.READY)
        self.manager.transition_process(p3.pid, ProcessState.RUNNING)

        new_list = self.manager.get_processes_by_state(ProcessState.NEW)
        ready_list = self.manager.get_processes_by_state(ProcessState.READY)
        running_list = self.manager.get_processes_by_state(ProcessState.RUNNING)
        term_list = self.manager.get_processes_by_state(ProcessState.TERMINATED)

        self.assertEqual([p.pid for p in new_list], [p1.pid])
        self.assertEqual([p.pid for p in ready_list], [p2.pid])
        self.assertEqual([p.pid for p in running_list], [p3.pid])
        self.assertEqual(len(term_list), 0)

        counts = self.manager.get_summary_counts()
        self.assertEqual(counts["total"], 3)
        self.assertEqual(counts["new"], 1)
        self.assertEqual(counts["ready"], 1)
        self.assertEqual(counts["running"], 1)
        self.assertEqual(counts["terminated"], 0)

    # 7. New -> Ready transition
    def test_07_new_to_ready_transition(self) -> None:
        """Verify allowed transition from NEW to READY."""
        proc = self.manager.create_process("Job-1")
        self.assertEqual(proc.state, ProcessState.NEW)
        self.manager.transition_process(proc.pid, ProcessState.READY, tick=5)
        self.assertEqual(proc.state, ProcessState.READY)
        self.assertEqual(proc.pcb.state, ProcessState.READY)
        # Check transition logged in PCB history
        self.assertIn((ProcessState.NEW, ProcessState.READY, 5), proc.state_history)

    # 8. Ready -> Running transition
    def test_08_ready_to_running_transition(self) -> None:
        """Verify allowed transition from READY to RUNNING (dispatch)."""
        proc = self.manager.create_process("Job-2")
        self.manager.transition_process(proc.pid, ProcessState.READY)
        self.manager.transition_process(proc.pid, ProcessState.RUNNING, tick=10)
        self.assertEqual(proc.state, ProcessState.RUNNING)

    # 9. Running -> Ready transition
    def test_09_running_to_ready_transition(self) -> None:
        """Verify allowed transition from RUNNING to READY (yield / preempt)."""
        proc = self.manager.create_process("Job-3")
        self.manager.transition_process(proc.pid, ProcessState.READY)
        self.manager.transition_process(proc.pid, ProcessState.RUNNING)
        self.manager.transition_process(proc.pid, ProcessState.READY, tick=15)
        self.assertEqual(proc.state, ProcessState.READY)

    # 10. Running -> Terminated transition
    def test_10_running_to_terminated_transition(self) -> None:
        """Verify allowed transition from RUNNING to TERMINATED."""
        proc = self.manager.create_process("Job-4")
        self.manager.transition_process(proc.pid, ProcessState.READY)
        self.manager.transition_process(proc.pid, ProcessState.RUNNING)
        self.manager.terminate_process(proc.pid, tick=20)
        self.assertEqual(proc.state, ProcessState.TERMINATED)

    # 11. Ready -> Terminated transition
    def test_11_ready_to_terminated_transition(self) -> None:
        """Verify allowed transition from READY to TERMINATED."""
        proc = self.manager.create_process("Job-5")
        self.manager.transition_process(proc.pid, ProcessState.READY)
        self.manager.terminate_process(proc.pid, tick=25)
        self.assertEqual(proc.state, ProcessState.TERMINATED)

    # 12. Rejection of invalid transitions
    def test_12_rejection_of_invalid_transitions(self) -> None:
        """Verify that all illegal state transitions raise InvalidStateTransitionError."""
        # NEW cannot go directly to RUNNING or TERMINATED
        p_new = self.manager.create_process("NewProc")
        with self.assertRaises(InvalidStateTransitionError):
            self.manager.transition_process(p_new.pid, ProcessState.RUNNING)
        with self.assertRaises(InvalidStateTransitionError):
            self.manager.transition_process(p_new.pid, ProcessState.TERMINATED)

        # READY cannot go to NEW
        p_ready = self.manager.create_process("ReadyProc")
        self.manager.transition_process(p_ready.pid, ProcessState.READY)
        with self.assertRaises(InvalidStateTransitionError):
            self.manager.transition_process(p_ready.pid, ProcessState.NEW)

        # RUNNING cannot go to NEW
        p_running = self.manager.create_process("RunningProc")
        self.manager.transition_process(p_running.pid, ProcessState.READY)
        self.manager.transition_process(p_running.pid, ProcessState.RUNNING)
        with self.assertRaises(InvalidStateTransitionError):
            self.manager.transition_process(p_running.pid, ProcessState.NEW)

    # 13. Rejection of reactivating terminated processes
    def test_13_rejection_of_reactivating_terminated_processes(self) -> None:
        """Verify that a terminated process can never become active again."""
        proc = self.manager.create_process("DeadProc")
        self.manager.transition_process(proc.pid, ProcessState.READY)
        self.manager.terminate_process(proc.pid)
        self.assertEqual(proc.state, ProcessState.TERMINATED)

        for target in [ProcessState.NEW, ProcessState.READY, ProcessState.RUNNING]:
            with self.subTest(target=target):
                with self.assertRaises(InvalidStateTransitionError):
                    self.manager.transition_process(proc.pid, target)

    # 14. Invalid process identifiers
    def test_14_invalid_process_identifiers(self) -> None:
        """Verify that operations with nonexistent or invalid PIDs fail cleanly."""
        self.assertIsNone(self.manager.get_process(999))
        self.assertIsNone(self.manager.get_process(-1))
        self.assertIsNone(self.manager.get_process("abc"))  # type: ignore

        with self.assertRaises(ProcessNotFoundError):
            self.manager.get_process_or_raise(999)

        with self.assertRaises(ProcessNotFoundError):
            self.manager.transition_process(999, ProcessState.READY)

        with self.assertRaises(ProcessNotFoundError):
            self.manager.terminate_process(999)

    # 15. Invalid creation input
    def test_15_invalid_creation_inputs(self) -> None:
        """Verify input validation for process creation."""
        # Empty or whitespace name
        with self.assertRaises(ValueError):
            self.manager.create_process("")
        with self.assertRaises(ValueError):
            self.manager.create_process("   ")
        with self.assertRaises(ValueError):
            self.manager.create_process(123)  # type: ignore

        # Negative arrival time
        with self.assertRaises(ValueError):
            self.manager.create_process("ValidName", arrival_time=-1)

        # Non-positive priority
        with self.assertRaises(ValueError):
            self.manager.create_process("ValidName", priority=0)
        with self.assertRaises(ValueError):
            self.manager.create_process("ValidName", priority=-5)

        # Invalid memory limit
        with self.assertRaises(ValueError):
            self.manager.create_process("ValidName", memory_limit_kb=0)
        with self.assertRaises(ValueError):
            self.manager.create_process("ValidName", memory_limit_kb=-50)


if __name__ == "__main__":
    unittest.main()
