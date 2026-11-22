"""First-Come, First-Served (FCFS) Disk Scheduling Algorithm."""

from typing import List
from core.disk.models import DiskConfig, DiskResult, DiskMovement, MovementType
from core.disk.validation import validate_disk_config


def schedule_fcfs(config: DiskConfig) -> DiskResult:
    """Execute FCFS disk scheduling.

    Requests are serviced strictly in arrival order without reordering.
    """
    validate_disk_config(config)

    current_pos = config.initial_head
    full_path: List[int] = [current_pos]
    service_order: List[int] = []
    movements: List[DiskMovement] = []
    total_movement = 0

    for step_idx, req in enumerate(config.requests, start=1):
        dist = abs(req - current_pos)
        total_movement += dist
        desc = f"Serviced request at cylinder {req} (moved {dist} cylinders)" if dist > 0 else f"Request at cylinder {req} already at head position"

        movements.append(
            DiskMovement(
                step_number=step_idx,
                from_cylinder=current_pos,
                to_cylinder=req,
                distance=dist,
                movement_type=MovementType.SERVICE,
                is_service=True,
                description=desc,
            )
        )
        service_order.append(req)
        full_path.append(req)
        current_pos = req

    req_count = len(service_order)
    avg_movement = total_movement / req_count if req_count > 0 else 0.0

    return DiskResult(
        algorithm_name="FCFS",
        config=config,
        service_order=service_order,
        full_path=full_path,
        movements=movements,
        total_movement=total_movement,
        requests_serviced=req_count,
        average_movement=avg_movement,
        final_head=current_pos,
        direction_used=config.direction.value,
    )
