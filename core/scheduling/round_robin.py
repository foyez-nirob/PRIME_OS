"""Round Robin (RR) preemptive CPU scheduling algorithm for PRIME OS."""

from collections import deque
from typing import Dict, List, Optional, Set
from core.process.process import Process
from core.scheduling.models import (
    SchedulingAlgorithm, GanttBlock, ProcessMetrics, SchedulingResult
)


def schedule_round_robin(processes: List[Process], time_quantum: int = 2) -> SchedulingResult:
    """Execute Round Robin (RR) preemptive CPU scheduling.

    Processes are scheduled cyclically with a fixed time quantum.
    New arrivals during a time slice are enqueued in FIFO ready queue
    before any preempted process is re-enqueued.
    """
    if time_quantum < 1:
        raise ValueError(f"Time quantum must be an integer >= 1. Got: {time_quantum}")

    if not processes:
        return SchedulingResult(
            algorithm=SchedulingAlgorithm.ROUND_ROBIN,
            gantt_chart=[],
            process_metrics=[],
            total_time=0,
            idle_time=0,
            cpu_utilization_percent=0.0,
            avg_waiting_time=0.0,
            avg_turnaround_time=0.0,
            avg_response_time=0.0,
            throughput=0.0,
            time_quantum=time_quantum,
        )

    # Validate process parameters
    for p in processes:
        if p.burst_time < 1:
            raise ValueError(f"Process PID {p.pid} has invalid burst time {p.burst_time}. Must be >= 1.")
        if p.arrival_time < 0:
            raise ValueError(f"Process PID {p.pid} has negative arrival time {p.arrival_time}.")

    proc_by_pid = {p.pid: p for p in processes}
    remaining_burst = {p.pid: p.burst_time for p in processes}
    first_start_time: Dict[int, Optional[int]] = {p.pid: None for p in processes}
    completion_time: Dict[int, int] = {}

    # Sort all processes by arrival time, then PID
    unarrived = sorted(processes, key=lambda p: (p.arrival_time, p.pid))
    ready_queue: deque[int] = deque()
    enqueued_pids: Set[int] = set()

    current_time = 0
    idle_time = 0
    gantt_chart: List[GanttBlock] = []

    # Enqueue any processes that arrive at tick 0
    while unarrived and unarrived[0].arrival_time <= current_time:
        p = unarrived.pop(0)
        ready_queue.append(p.pid)
        enqueued_pids.add(p.pid)

    total_processes = len(processes)

    while len(completion_time) < total_processes:
        if not ready_queue:
            # CPU is idle waiting for the next arrival
            next_proc = unarrived[0]
            gap = next_proc.arrival_time - current_time

            gantt_chart.append(GanttBlock(
                pid=None,
                process_name="IDLE",
                start_time=current_time,
                end_time=next_proc.arrival_time,
                is_idle=True
            ))
            idle_time += gap
            current_time = next_proc.arrival_time

            # Enqueue all processes arriving at this new current_time
            while unarrived and unarrived[0].arrival_time <= current_time:
                p = unarrived.pop(0)
                ready_queue.append(p.pid)
                enqueued_pids.add(p.pid)

        # Dequeue the next process to execute
        curr_pid = ready_queue.popleft()
        curr_proc = proc_by_pid[curr_pid]

        if first_start_time[curr_pid] is None:
            first_start_time[curr_pid] = current_time

        exec_duration = min(time_quantum, remaining_burst[curr_pid])
        start_time = current_time
        end_time = start_time + exec_duration

        # Record Gantt block
        # If the last block in gantt_chart was for the same process, we could coalesce,
        # but in standard scheduling visualizers, individual slices are distinct or merged.
        # Keeping separate intervals or coalescing continuous execution of same PID:
        gantt_chart.append(GanttBlock(
            pid=curr_proc.pid,
            process_name=curr_proc.name,
            start_time=start_time,
            end_time=end_time,
            is_idle=False
        ))

        remaining_burst[curr_pid] -= exec_duration
        current_time = end_time

        # Enqueue any new processes that arrived during this execution interval (t_start, t_end]
        while unarrived and unarrived[0].arrival_time <= current_time:
            p = unarrived.pop(0)
            ready_queue.append(p.pid)
            enqueued_pids.add(p.pid)

        # Check if current process has remaining burst
        if remaining_burst[curr_pid] > 0:
            ready_queue.append(curr_pid)
        else:
            completion_time[curr_pid] = current_time

    # Calculate metrics
    process_metrics: List[ProcessMetrics] = []
    for p in processes:
        c_time = completion_time[p.pid]
        ta_time = c_time - p.arrival_time
        w_time = ta_time - p.burst_time
        f_start = first_start_time[p.pid]
        r_time = (f_start - p.arrival_time) if f_start is not None else 0

        process_metrics.append(ProcessMetrics(
            pid=p.pid,
            name=p.name,
            arrival_time=p.arrival_time,
            burst_time=p.burst_time,
            priority=p.priority,
            completion_time=c_time,
            turnaround_time=ta_time,
            waiting_time=w_time,
            response_time=r_time
        ))

    n = len(process_metrics)
    total_time = current_time
    busy_time = total_time - idle_time

    avg_wait = sum(m.waiting_time for m in process_metrics) / n if n > 0 else 0.0
    avg_ta = sum(m.turnaround_time for m in process_metrics) / n if n > 0 else 0.0
    avg_resp = sum(m.response_time for m in process_metrics) / n if n > 0 else 0.0
    utilization = (busy_time / total_time * 100.0) if total_time > 0 else 0.0
    throughput = (n / total_time) if total_time > 0 else 0.0

    return SchedulingResult(
        algorithm=SchedulingAlgorithm.ROUND_ROBIN,
        gantt_chart=gantt_chart,
        process_metrics=process_metrics,
        total_time=total_time,
        idle_time=idle_time,
        cpu_utilization_percent=round(utilization, 2),
        avg_waiting_time=round(avg_wait, 2),
        avg_turnaround_time=round(avg_ta, 2),
        avg_response_time=round(avg_resp, 2),
        throughput=round(throughput, 4),
        time_quantum=time_quantum,
    )
