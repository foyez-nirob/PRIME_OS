"""Shortest Seek Time First (SSTF) Disk Scheduling Algorithm."""

from typing import List
from core.disk.models import DiskConfig, DiskResult, DiskMovement, MovementType
from core.disk.validation import validate_disk_config


def schedule_sstf(config: DiskConfig) -> DiskResult:
    """Execute SSTF disk scheduling.

    At each step, services the pending request closest to the current head position.
    Deterministic tie-breaking: selects the lower cylinder number when distances are identical.
    """
    validate_disk_config(config)

    current_pos = config.initial_head
    pending = list(config.requests)
    full_path: List[int] = [current_pos]
    service_order: List[int] = []
    movements: List[DiskMovement] = []
    total_movement = 0
    step_idx = 1

    while pending:
        # Sort key: (distance_to_head, cylinder_value)
        # This guarantees deterministic choice of smaller cylinder on tie
        pending.sort(key=lambda r: (abs(r - current_pos), r))
        chosen = pending.pop(0)

        dist = abs(chosen - current_pos)
        total_movement += dist
        desc = (
            f"Serviced closest request at cylinder {chosen} (seek distance {dist})"
            if dist > 0 else f"Request at cylinder {chosen} already at head"
        )

        movements.append(
            DiskMovement(
                step_number=step_idx,
                from_cylinder=current_pos,
                to_cylinder=chosen,
                distance=dist,
                movement_type=MovementType.SERVICE,
                is_service=True,
                description=desc,
            )
        )
        service_order.append(chosen)
        full_path.append(chosen)
        current_pos = chosen
        step_idx += 1

    req_count = len(service_order)
    avg_movement = total_movement / req_count if req_count > 0 else 0.0

    return DiskResult(
        algorithm_name="SSTF",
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
