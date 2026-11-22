"""Central CPU Scheduler service providing scheduling execution and timeline stepping."""

from typing import List, Optional, Dict
from core.process.process import Process
from core.scheduling.models import (
    SchedulingAlgorithm, GanttBlock, ProcessMetrics, SchedulingResult, ScheduleStepState
)
from core.scheduling.fcfs import schedule_fcfs
from core.scheduling.sjf import schedule_sjf
from core.scheduling.round_robin import schedule_round_robin
from simulation.history import HistoryManager
from simulation.timeline import Timeline


class CPUScheduler:
    """Coordinates algorithm execution, performance metrics, and timeline state stepping."""

    def __init__(self) -> None:
        self.history = HistoryManager[ScheduleStepState](max_history=5000)
        self.timeline = Timeline(initial_tick=0)
        self._current_result: Optional[SchedulingResult] = None
        self._timeline_steps: List[ScheduleStepState] = []

    def schedule(
        self,
        algorithm: SchedulingAlgorithm,
        processes: List[Process],
        time_quantum: int = 2
    ) -> SchedulingResult:
        """Execute the chosen scheduling algorithm on the process list."""
        if algorithm == SchedulingAlgorithm.FCFS:
            result = schedule_fcfs(processes)
        elif algorithm == SchedulingAlgorithm.SJF:
            result = schedule_sjf(processes)
        elif algorithm == SchedulingAlgorithm.ROUND_ROBIN:
            result = schedule_round_robin(processes, time_quantum=time_quantum)
        else:
            raise ValueError(f"Unsupported scheduling algorithm: {algorithm}")

        self._current_result = result
        self._timeline_steps = self._build_step_states(result, processes)
        self.reset_simulation()
        return result

    def _build_step_states(
        self, result: SchedulingResult, processes: List[Process]
    ) -> List[ScheduleStepState]:
        """Pre-compute discrete tick-by-tick state snapshots for step-by-step simulation."""
        if not result.gantt_chart or result.total_time == 0:
            return []

        proc_map = {p.pid: p for p in processes}
        total_time = result.total_time
        steps: List[ScheduleStepState] = []

        for t in range(total_time + 1):
            # Find which block covers tick t (or at boundary t == total_time)
            active_block = None
            for b in result.gantt_chart:
                if b.start_time <= t < b.end_time:
                    active_block = b
                    break
            if active_block is None and t == total_time and result.gantt_chart:
                active_block = result.gantt_chart[-1]

            running_pid = None
            running_name = "IDLE"
            is_idle = True

            if active_block and not active_block.is_idle and t < total_time:
                running_pid = active_block.pid
                running_name = active_block.process_name
                is_idle = False

            # Find processes that have arrived by time t and not yet completed by time t
            completed = []
            for m in result.process_metrics:
                if m.completion_time <= t:
                    completed.append(m.pid)

            # Ready queue at time t: arrived <= t, not completed, and not currently running
            ready = []
            for p in processes:
                if p.arrival_time <= t and p.pid not in completed and p.pid != running_pid:
                    ready.append(p.pid)

            # Gantt blocks so far (clipped to tick t)
            gantt_so_far = []
            for b in result.gantt_chart:
                if b.end_time <= t:
                    gantt_so_far.append(b)
                elif b.start_time < t < b.end_time:
                    gantt_so_far.append(GanttBlock(
                        pid=b.pid,
                        process_name=b.process_name,
                        start_time=b.start_time,
                        end_time=t,
                        is_idle=b.is_idle
                    ))

            steps.append(ScheduleStepState(
                current_time=t,
                running_process_pid=running_pid,
                running_process_name=running_name,
                ready_queue_pids=ready,
                completed_pids=completed,
                gantt_so_far=gantt_so_far,
                is_idle=is_idle
            ))

        return steps

    def reset_simulation(self) -> Optional[ScheduleStepState]:
        """Reset the simulation timeline back to tick 0."""
        self.timeline.reset()
        self.history.clear()
        if self._timeline_steps:
            return self._timeline_steps[0]
        return None

    def get_step_at(self, tick: int) -> Optional[ScheduleStepState]:
        """Get the state snapshot at the specified tick."""
        if not self._timeline_steps:
            return None
        clamped = max(0, min(len(self._timeline_steps) - 1, tick))
        return self._timeline_steps[clamped]

    def next_step(self) -> Optional[ScheduleStepState]:
        """Advance simulation by 1 tick, saving prior state to history."""
        curr_tick = self.timeline.current_tick
        if not self._timeline_steps or curr_tick >= len(self._timeline_steps) - 1:
            return self.get_step_at(curr_tick)

        current_state = self._timeline_steps[curr_tick]
        self.history.save_state(current_state)

        next_tick = self.timeline.advance(1)
        return self._timeline_steps[next_tick]

    def previous_step(self) -> Optional[ScheduleStepState]:
        """Rewind simulation by 1 tick, restoring previous state from history."""
        if not self.history.can_undo:
            return self.get_step_at(self.timeline.current_tick)

        prev_state = self.history.restore_previous_state()
        if prev_state is not None:
            self.timeline.set_tick(prev_state.current_time)
            return prev_state
        return None
