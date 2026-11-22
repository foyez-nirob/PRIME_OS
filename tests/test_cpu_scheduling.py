"""Automated unit tests for PRIME OS CPU Scheduling algorithms and scheduler service."""

import unittest
from core.process.process import Process
from core.scheduling.models import (
    SchedulingAlgorithm, GanttBlock, SchedulingResult
)
from core.scheduling.fcfs import schedule_fcfs
from core.scheduling.sjf import schedule_sjf
from core.scheduling.round_robin import schedule_round_robin
from core.scheduling.scheduler import CPUScheduler


class TestCPUScheduling(unittest.TestCase):
    """Test suite for FCFS, SJF, Round Robin, and timeline simulation."""

    # 1. FCFS Standard Textbook Workload
    def test_fcfs_basic_workload(self) -> None:
        """Verify FCFS with canonical Silberschatz textbook workload (arrival=0)."""
        p1 = Process(pid=1, name="P1", arrival_time=0, burst_time=24)
        p2 = Process(pid=2, name="P2", arrival_time=0, burst_time=3)
        p3 = Process(pid=3, name="P3", arrival_time=0, burst_time=3)

        result = schedule_fcfs([p1, p2, p3])

        # Gantt chart: P1 [0-24], P2 [24-27], P3 [27-30]
        self.assertEqual(len(result.gantt_chart), 3)
        self.assertEqual(result.gantt_chart[0], GanttBlock(1, "P1", 0, 24, False))
        self.assertEqual(result.gantt_chart[1], GanttBlock(2, "P2", 24, 27, False))
        self.assertEqual(result.gantt_chart[2], GanttBlock(3, "P3", 27, 30, False))

        # Metrics verification
        m1 = result.process_metrics[0]
        m2 = result.process_metrics[1]
        m3 = result.process_metrics[2]

        self.assertEqual(m1.waiting_time, 0)
        self.assertEqual(m2.waiting_time, 24)
        self.assertEqual(m3.waiting_time, 27)
        self.assertEqual(result.avg_waiting_time, 17.0)

        self.assertEqual(m1.turnaround_time, 24)
        self.assertEqual(m2.turnaround_time, 27)
        self.assertEqual(m3.turnaround_time, 30)
        self.assertEqual(result.avg_turnaround_time, 27.0)

        self.assertEqual(result.total_time, 30)
        self.assertEqual(result.idle_time, 0)
        self.assertEqual(result.cpu_utilization_percent, 100.0)

    # 2. FCFS Staggered Arrivals & CPU Idle Intervals
    def test_fcfs_staggered_arrivals_and_idle(self) -> None:
        """Verify FCFS handles idle gaps before and between process arrivals."""
        p1 = Process(pid=1, name="P1", arrival_time=2, burst_time=3)
        p2 = Process(pid=2, name="P2", arrival_time=7, burst_time=2)

        result = schedule_fcfs([p1, p2])

        # Expected: IDLE [0-2], P1 [2-5], IDLE [5-7], P2 [7-9]
        self.assertEqual(len(result.gantt_chart), 4)
        self.assertTrue(result.gantt_chart[0].is_idle)
        self.assertEqual(result.gantt_chart[0].duration, 2)

        self.assertEqual(result.gantt_chart[1].pid, 1)
        self.assertEqual(result.gantt_chart[1].start_time, 2)
        self.assertEqual(result.gantt_chart[1].end_time, 5)

        self.assertTrue(result.gantt_chart[2].is_idle)
        self.assertEqual(result.gantt_chart[2].duration, 2)

        self.assertEqual(result.gantt_chart[3].pid, 2)
        self.assertEqual(result.gantt_chart[3].start_time, 7)
        self.assertEqual(result.gantt_chart[3].end_time, 9)

        self.assertEqual(result.idle_time, 4)
        self.assertEqual(result.total_time, 9)

    # 3. FCFS Tie-Breaking
    def test_fcfs_tie_breaking(self) -> None:
        """Verify FCFS breaks arrival ties stably by lowest PID."""
        p1 = Process(pid=1, name="P1", arrival_time=1, burst_time=5)
        p2 = Process(pid=2, name="P2", arrival_time=1, burst_time=2)

        result = schedule_fcfs([p2, p1])  # Input in reverse PID order
        self.assertEqual(result.gantt_chart[1].pid, 1)
        self.assertEqual(result.gantt_chart[2].pid, 2)

    # 4. Non-preemptive SJF Standard Workload
    def test_sjf_basic_workload(self) -> None:
        """Verify non-preemptive SJF with canonical textbook workload."""
        p1 = Process(pid=1, name="P1", arrival_time=0, burst_time=6)
        p2 = Process(pid=2, name="P2", arrival_time=0, burst_time=8)
        p3 = Process(pid=3, name="P3", arrival_time=0, burst_time=7)
        p4 = Process(pid=4, name="P4", arrival_time=0, burst_time=3)

        result = schedule_sjf([p1, p2, p3, p4])

        # Execution order: P4 (3), P1 (6), P3 (7), P2 (8)
        execution_pids = [b.pid for b in result.gantt_chart]
        self.assertEqual(execution_pids, [4, 1, 3, 2])

        # Check times
        self.assertEqual(result.gantt_chart[0], GanttBlock(4, "P4", 0, 3, False))
        self.assertEqual(result.gantt_chart[1], GanttBlock(1, "P1", 3, 9, False))
        self.assertEqual(result.gantt_chart[2], GanttBlock(3, "P3", 9, 16, False))
        self.assertEqual(result.gantt_chart[3], GanttBlock(2, "P2", 16, 24, False))

        self.assertEqual(result.avg_waiting_time, 7.0)
        self.assertEqual(result.avg_turnaround_time, 13.0)

    # 5. Non-preemptive SJF Staggered Arrivals (Non-preemptive behavior)
    def test_sjf_non_preemptive_staggered_arrivals(self) -> None:
        """Verify SJF does NOT preempt currently executing process when shorter arrives."""
        p1 = Process(pid=1, name="P1", arrival_time=0, burst_time=7)
        p2 = Process(pid=2, name="P2", arrival_time=2, burst_time=4)
        p3 = Process(pid=3, name="P3", arrival_time=4, burst_time=1)
        p4 = Process(pid=4, name="P4", arrival_time=5, burst_time=4)

        result = schedule_sjf([p1, p2, p3, p4])

        # At t=0, only P1 arrived -> runs 0-7
        # At t=7, P2(4), P3(1), P4(4) arrived -> P3 shortest -> runs 7-8
        # At t=8, P2(4) and P4(4) tie -> P2 arrived earlier (2 < 5) -> runs 8-12
        # At t=12, P4 runs 12-16
        order = [b.pid for b in result.gantt_chart]
        self.assertEqual(order, [1, 3, 2, 4])
        self.assertEqual(result.gantt_chart[0].end_time, 7)
        self.assertEqual(result.gantt_chart[1].end_time, 8)
        self.assertEqual(result.gantt_chart[2].end_time, 12)
        self.assertEqual(result.gantt_chart[3].end_time, 16)

    # 6. Round Robin Canonical Textbook Workload (q=4)
    def test_round_robin_basic(self) -> None:
        """Verify Round Robin preemptive scheduling with canonical Silberschatz workload (q=4)."""
        p1 = Process(pid=1, name="P1", arrival_time=0, burst_time=24)
        p2 = Process(pid=2, name="P2", arrival_time=0, burst_time=3)
        p3 = Process(pid=3, name="P3", arrival_time=0, burst_time=3)

        result = schedule_round_robin([p1, p2, p3], time_quantum=4)

        # Expected Gantt slices:
        # P1 [0-4] -> P2 [4-7] (done) -> P3 [7-10] (done) -> P1 [10-14] -> P1 [14-18] -> P1 [18-22] -> P1 [22-26] -> P1 [26-30]
        pids = [b.pid for b in result.gantt_chart]
        self.assertEqual(pids, [1, 2, 3, 1, 1, 1, 1, 1])

        m1 = result.process_metrics[0]
        m2 = result.process_metrics[1]
        m3 = result.process_metrics[2]

        self.assertEqual(m2.completion_time, 7)
        self.assertEqual(m3.completion_time, 10)
        self.assertEqual(m1.completion_time, 30)

        # Waiting time: P1=6, P2=4, P3=7 -> avg = 17/3 = 5.67
        self.assertEqual(m1.waiting_time, 6)
        self.assertEqual(m2.waiting_time, 4)
        self.assertEqual(m3.waiting_time, 7)
        self.assertEqual(result.avg_waiting_time, 5.67)

        # Response time: P1=0, P2=4, P3=7 -> avg = 11/3 = 3.67
        self.assertEqual(m1.response_time, 0)
        self.assertEqual(m2.response_time, 4)
        self.assertEqual(m3.response_time, 7)
        self.assertEqual(result.avg_response_time, 3.67)

    # 7. Round Robin with Quantum = 1
    def test_round_robin_quantum_1(self) -> None:
        """Verify Round Robin with small quantum = 1 strictly alternates single cycles."""
        p1 = Process(pid=1, name="P1", arrival_time=0, burst_time=2)
        p2 = Process(pid=2, name="P2", arrival_time=0, burst_time=3)

        result = schedule_round_robin([p1, p2], time_quantum=1)
        # Slices: P1 [0-1], P2 [1-2], P1 [2-3] (done), P2 [3-4], P2 [4-5] (done)
        pids = [b.pid for b in result.gantt_chart]
        self.assertEqual(pids, [1, 2, 1, 2, 2])
        self.assertEqual(result.total_time, 5)

    # 8. Round Robin Large Quantum Degenerates to FCFS
    def test_round_robin_large_quantum_matches_fcfs(self) -> None:
        """Verify that Round Robin with quantum >= max burst time behaves like FCFS."""
        p1 = Process(pid=1, name="P1", arrival_time=0, burst_time=5)
        p2 = Process(pid=2, name="P2", arrival_time=0, burst_time=3)

        rr_res = schedule_round_robin([p1, p2], time_quantum=10)
        fcfs_res = schedule_fcfs([p1, p2])

        self.assertEqual(rr_res.avg_waiting_time, fcfs_res.avg_waiting_time)
        self.assertEqual(rr_res.avg_turnaround_time, fcfs_res.avg_turnaround_time)
        self.assertEqual(rr_res.total_time, fcfs_res.total_time)

    # 9. Round Robin with Idle Gap Between Arrivals
    def test_round_robin_with_idle(self) -> None:
        """Verify Round Robin inserts idle intervals when queue is empty awaiting arrivals."""
        p1 = Process(pid=1, name="P1", arrival_time=0, burst_time=2)
        p2 = Process(pid=2, name="P2", arrival_time=5, burst_time=2)

        result = schedule_round_robin([p1, p2], time_quantum=2)
        # P1 [0-2], IDLE [2-5], P2 [5-7]
        self.assertEqual(len(result.gantt_chart), 3)
        self.assertEqual(result.gantt_chart[0].pid, 1)
        self.assertTrue(result.gantt_chart[1].is_idle)
        self.assertEqual(result.gantt_chart[1].duration, 3)
        self.assertEqual(result.gantt_chart[2].pid, 2)
        self.assertEqual(result.total_time, 7)

    # 10. Empty Workload for All Algorithms
    def test_empty_workload_all_algorithms(self) -> None:
        """Verify all three algorithms handle an empty process list gracefully."""
        for fn in [schedule_fcfs, schedule_sjf, lambda procs: schedule_round_robin(procs, 2)]:
            res = fn([])
            self.assertEqual(len(res.gantt_chart), 0)
            self.assertEqual(len(res.process_metrics), 0)
            self.assertEqual(res.total_time, 0)
            self.assertEqual(res.avg_waiting_time, 0.0)

    # 11. Single Process Workload
    def test_single_process_all_algorithms(self) -> None:
        """Verify single process execution across all algorithms."""
        for fn in [schedule_fcfs, schedule_sjf, lambda procs: schedule_round_robin(procs, 2)]:
            p = Process(pid=1, name="Solo", arrival_time=3, burst_time=4)
            res = fn([p])
            self.assertEqual(res.total_time, 7)
            self.assertEqual(res.process_metrics[0].waiting_time, 0)
            self.assertEqual(res.process_metrics[0].turnaround_time, 4)
            self.assertEqual(res.process_metrics[0].response_time, 0)

    # 12. Input Validation (Negative arrival, zero burst, invalid quantum)
    def test_input_validation(self) -> None:
        """Verify invalid process attributes and quantum values are rejected."""
        p_bad_burst = Process(pid=1, name="Bad", arrival_time=0, burst_time=1)
        p_bad_burst.pcb.burst_time = 0

        p_bad_arrival = Process(pid=2, name="Bad", arrival_time=0, burst_time=2)
        p_bad_arrival.pcb.arrival_time = -1

        for fn in [schedule_fcfs, schedule_sjf, lambda procs: schedule_round_robin(procs, 2)]:
            with self.assertRaises(ValueError):
                fn([p_bad_burst])
            with self.assertRaises(ValueError):
                fn([p_bad_arrival])

        # Negative / zero quantum
        with self.assertRaises(ValueError):
            schedule_round_robin([], time_quantum=0)
        with self.assertRaises(ValueError):
            schedule_round_robin([], time_quantum=-2)

    # 13. CPUScheduler Service Routing
    def test_cpu_scheduler_routing(self) -> None:
        """Verify CPUScheduler routes correctly to all three algorithms."""
        scheduler = CPUScheduler()
        procs = [
            Process(pid=1, name="A", arrival_time=0, burst_time=4),
            Process(pid=2, name="B", arrival_time=1, burst_time=2),
        ]

        res_fcfs = scheduler.schedule(SchedulingAlgorithm.FCFS, procs)
        self.assertEqual(res_fcfs.algorithm, SchedulingAlgorithm.FCFS)

        res_sjf = scheduler.schedule(SchedulingAlgorithm.SJF, procs)
        self.assertEqual(res_sjf.algorithm, SchedulingAlgorithm.SJF)

        res_rr = scheduler.schedule(SchedulingAlgorithm.ROUND_ROBIN, procs, time_quantum=2)
        self.assertEqual(res_rr.algorithm, SchedulingAlgorithm.ROUND_ROBIN)

    # 14. Step-by-Step Simulation Stepping and History Rewind
    def test_scheduler_step_by_step_and_time_travel(self) -> None:
        """Verify next_step and previous_step faithfully reproduce timeline state."""
        scheduler = CPUScheduler()
        procs = [
            Process(pid=1, name="A", arrival_time=0, burst_time=3),
            Process(pid=2, name="B", arrival_time=1, burst_time=2),
        ]
        res = scheduler.schedule(SchedulingAlgorithm.FCFS, procs)

        # Initial tick is 0
        state0 = scheduler.reset_simulation()
        self.assertIsNotNone(state0)
        assert state0 is not None
        self.assertEqual(state0.current_time, 0)
        self.assertEqual(state0.running_process_pid, 1)

        # Step forward 1
        state1 = scheduler.next_step()
        self.assertIsNotNone(state1)
        assert state1 is not None
        self.assertEqual(state1.current_time, 1)
        self.assertEqual(state1.running_process_pid, 1)
        self.assertIn(2, state1.ready_queue_pids)

        # Step forward 2
        state2 = scheduler.next_step()
        self.assertIsNotNone(state2)
        assert state2 is not None
        self.assertEqual(state2.current_time, 2)

        # Time-travel: Rewind to tick 1
        prev1 = scheduler.previous_step()
        self.assertIsNotNone(prev1)
        assert prev1 is not None
        self.assertEqual(prev1.current_time, 1)

        # Time-travel: Rewind to tick 0
        prev0 = scheduler.previous_step()
        self.assertIsNotNone(prev0)
        assert prev0 is not None
        self.assertEqual(prev0.current_time, 0)


if __name__ == "__main__":
    unittest.main()
