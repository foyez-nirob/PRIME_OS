"""Shortest Job First (SJF) non-preemptive CPU scheduling algorithm for PRIME OS."""

from typing import List, Set
from core.process.process import Process
from core.scheduling.models import (
    SchedulingAlgorithm, GanttBlock, ProcessMetrics, SchedulingResult
)


def schedule_sjf(processes: List[Process]) -> SchedulingResult:
    """Execute Shortest Job First (SJF) non-preemptive CPU scheduling.

    At each decision point, the available arrived process with the shortest burst time
    is selected and executed non-preemptively to completion.
    Ties are broken by earliest arrival time, then lowest PID.
    """
    if not processes:
        return SchedulingResult(
            algorithm=SchedulingAlgorithm.SJF,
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

    completed_pids: Set[int] = set()
    total_processes = len(processes)
    current_time = 0
    idle_time = 0
    gantt_chart: List[GanttBlock] = []
    metrics_map = {}

    while len(completed_pids) < total_processes:
        # Find all uncompleted processes that have arrived by current_time
        available = [
            p for p in processes
            if p.pid not in completed_pids and p.arrival_time <= current_time
        ]

        if not available:
            # Advance CPU time to the earliest arrival among remaining processes
            remaining = [p for p in processes if p.pid not in completed_pids]
            next_arrival = min(p.arrival_time for p in remaining)
            gap = next_arrival - current_time

            gantt_chart.append(GanttBlock(
                pid=None,
                process_name="IDLE",
                start_time=current_time,
                end_time=next_arrival,
                is_idle=True
            ))
            idle_time += gap
            current_time = next_arrival

            available = [
                p for p in processes
                if p.pid not in completed_pids and p.arrival_time <= current_time
            ]

        # Select process with shortest burst time (tie-breaking: arrival_time, then PID)
        best_proc = min(available, key=lambda p: (p.burst_time, p.arrival_time, p.pid))

        start_time = current_time
        end_time = start_time + best_proc.burst_time
        gantt_chart.append(GanttBlock(
            pid=best_proc.pid,
            process_name=best_proc.name,
            start_time=start_time,
            end_time=end_time,
            is_idle=False
        ))

        completion_time = end_time
        turnaround_time = completion_time - best_proc.arrival_time
        waiting_time = turnaround_time - best_proc.burst_time
        response_time = start_time - best_proc.arrival_time

        metrics_map[best_proc.pid] = ProcessMetrics(
            pid=best_proc.pid,
            name=best_proc.name,
            arrival_time=best_proc.arrival_time,
            burst_time=best_proc.burst_time,
            priority=best_proc.priority,
            completion_time=completion_time,
            turnaround_time=turnaround_time,
            waiting_time=waiting_time,
            response_time=response_time
        )

        completed_pids.add(best_proc.pid)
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
        algorithm=SchedulingAlgorithm.SJF,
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
