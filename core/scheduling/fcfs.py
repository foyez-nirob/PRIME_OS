"""First-Come, First-Served (FCFS) CPU scheduling algorithm for PRIME OS."""

from typing import List
from core.process.process import Process
from core.scheduling.models import (
    SchedulingAlgorithm, GanttBlock, ProcessMetrics, SchedulingResult
)


def schedule_fcfs(processes: List[Process]) -> SchedulingResult:
    """Execute First-Come, First-Served (FCFS) CPU scheduling.

    Processes are ordered strictly by arrival time (ties broken by PID).
    Non-preemptive execution runs each process to completion.
    """
    if not processes:
        return SchedulingResult(
            algorithm=SchedulingAlgorithm.FCFS,
            gantt_chart=[],
            process_metrics=[],
            total_time=0,
            idle_time=0,
            cpu_utilization_percent=0.0,
            avg_waiting_time=0.0,
            avg_turnaround_time=0.0,
            avg_response_time=0.0,
            throughput=0.0,
        )

    # Validate process parameters
    for p in processes:
        if p.burst_time < 1:
            raise ValueError(f"Process PID {p.pid} has invalid burst time {p.burst_time}. Must be >= 1.")
        if p.arrival_time < 0:
            raise ValueError(f"Process PID {p.pid} has negative arrival time {p.arrival_time}.")

    # Sort stably by arrival time, then PID
    sorted_procs = sorted(processes, key=lambda p: (p.arrival_time, p.pid))

    current_time = 0
    idle_time = 0
    gantt_chart: List[GanttBlock] = []
    metrics_map = {}

    for p in sorted_procs:
        # Check for CPU idle interval
        if current_time < p.arrival_time:
            gap = p.arrival_time - current_time
            gantt_chart.append(GanttBlock(
                pid=None,
                process_name="IDLE",
                start_time=current_time,
                end_time=p.arrival_time,
                is_idle=True
            ))
            idle_time += gap
            current_time = p.arrival_time

        start_time = current_time
        end_time = start_time + p.burst_time
        gantt_chart.append(GanttBlock(
            pid=p.pid,
            process_name=p.name,
            start_time=start_time,
            end_time=end_time,
            is_idle=False
        ))

        completion_time = end_time
        turnaround_time = completion_time - p.arrival_time
        waiting_time = turnaround_time - p.burst_time
        response_time = start_time - p.arrival_time  # Same as waiting time for non-preemptive

        metrics_map[p.pid] = ProcessMetrics(
            pid=p.pid,
            name=p.name,
            arrival_time=p.arrival_time,
            burst_time=p.burst_time,
            priority=p.priority,
            completion_time=completion_time,
            turnaround_time=turnaround_time,
            waiting_time=waiting_time,
            response_time=response_time
        )
        current_time = end_time

    # Return metrics in original process input order
    process_metrics = [metrics_map[p.pid] for p in processes]
    n = len(process_metrics)
    total_time = current_time
    busy_time = total_time - idle_time

    avg_wait = sum(m.waiting_time for m in process_metrics) / n if n > 0 else 0.0
    avg_ta = sum(m.turnaround_time for m in process_metrics) / n if n > 0 else 0.0
    avg_resp = sum(m.response_time for m in process_metrics) / n if n > 0 else 0.0
    utilization = (busy_time / total_time * 100.0) if total_time > 0 else 0.0
    throughput = (n / total_time) if total_time > 0 else 0.0

    return SchedulingResult(
        algorithm=SchedulingAlgorithm.FCFS,
        gantt_chart=gantt_chart,
        process_metrics=process_metrics,
        total_time=total_time,
        idle_time=idle_time,
        cpu_utilization_percent=round(utilization, 2),
        avg_waiting_time=round(avg_wait, 2),
        avg_turnaround_time=round(avg_ta, 2),
        avg_response_time=round(avg_resp, 2),
        throughput=round(throughput, 4),
    )
