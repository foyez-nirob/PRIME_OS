"""Circular LOOK (C-LOOK) Disk Scheduling Algorithm."""

from typing import List
from core.disk.models import DiskConfig, DiskResult, DiskMovement, MovementType, Direction
from core.disk.validation import validate_disk_config


def schedule_c_look(config: DiskConfig) -> DiskResult:
    """Execute C-LOOK (Circular LOOK) disk scheduling.

    Sweeps in the chosen direction up to the last request in that direction,
    then jumps directly to the furthest request at the other end without touching
    disk boundaries, and continues servicing in the original direction.
    """
    validate_disk_config(config)

    current_pos = config.initial_head
    full_path: List[int] = [current_pos]
    service_order: List[int] = []
    movements: List[DiskMovement] = []
    total_movement = 0
    step_idx = 1

    if not config.requests:
        return DiskResult(
            algorithm_name="C-LOOK",
            config=config,
            service_order=[],
            full_path=full_path,
            movements=[],
            total_movement=0,
            requests_serviced=0,
            average_movement=0.0,
            final_head=current_pos,
            direction_used=config.direction.value,
        )

    if config.direction == Direction.RIGHT:
        right_reqs = sorted([r for r in config.requests if r >= current_pos])
        left_reqs = sorted([r for r in config.requests if r < current_pos])

        # 1. Service requests to the right (ascending)
        for req in right_reqs:
            dist = abs(req - current_pos)
            total_movement += dist
            movements.append(
                DiskMovement(
                    step_number=step_idx,
                    from_cylinder=current_pos,
                    to_cylinder=req,
                    distance=dist,
                    movement_type=MovementType.SERVICE,
                    is_service=True,
                    description=f"Serviced request at cylinder {req} (moving right)",
                )
            )
            service_order.append(req)
            full_path.append(req)
            current_pos = req
            step_idx += 1

        # 2. If requests remain on the left, circular jump directly to lowest pending request
        if left_reqs:
            lowest_req = left_reqs[0]
            jump_dist = abs(current_pos - lowest_req)
            total_movement += jump_dist
            movements.append(
                DiskMovement(
                    step_number=step_idx,
                    from_cylinder=current_pos,
                    to_cylinder=lowest_req,
                    distance=jump_dist,
                    movement_type=MovementType.WRAPAROUND,
                    is_service=True,
                    description=f"Circular jump to lowest request at cylinder {lowest_req} (servicing on arrival)",
                )
            )
            service_order.append(lowest_req)
            full_path.append(lowest_req)
            current_pos = lowest_req
            step_idx += 1

            # 3. Service remaining requests to the right (ascending)
            for req in left_reqs[1:]:
                dist = abs(req - current_pos)
                total_movement += dist
                movements.append(
                    DiskMovement(
                        step_number=step_idx,
                        from_cylinder=current_pos,
                        to_cylinder=req,
                        distance=dist,
                        movement_type=MovementType.SERVICE,
                        is_service=True,
                        description=f"Serviced request at cylinder {req} (post-jump moving right)",
                    )
                )
                service_order.append(req)
                full_path.append(req)
                current_pos = req
                step_idx += 1

    else:
        # Direction.LEFT
        left_reqs = sorted([r for r in config.requests if r <= current_pos], reverse=True)
        right_reqs = sorted([r for r in config.requests if r > current_pos], reverse=True)

        # 1. Service requests to the left (descending)
        for req in left_reqs:
            dist = abs(req - current_pos)
            total_movement += dist
            movements.append(
                DiskMovement(
                    step_number=step_idx,
                    from_cylinder=current_pos,
                    to_cylinder=req,
                    distance=dist,
                    movement_type=MovementType.SERVICE,
                    is_service=True,
                    description=f"Serviced request at cylinder {req} (moving left)",
                )
            )
            service_order.append(req)
            full_path.append(req)
            current_pos = req
            step_idx += 1

        # 2. If requests remain on the right, circular jump directly to highest pending request
        if right_reqs:
            highest_req = right_reqs[0]
            jump_dist = abs(highest_req - current_pos)
            total_movement += jump_dist
            movements.append(
                DiskMovement(
                    step_number=step_idx,
                    from_cylinder=current_pos,
                    to_cylinder=highest_req,
                    distance=jump_dist,
                    movement_type=MovementType.WRAPAROUND,
                    is_service=True,
                    description=f"Circular jump to highest request at cylinder {highest_req} (servicing on arrival)",
                )
            )
            service_order.append(highest_req)
            full_path.append(highest_req)
            current_pos = highest_req
            step_idx += 1

            # 3. Service remaining requests to the left (descending)
            for req in right_reqs[1:]:
                dist = abs(req - current_pos)
                total_movement += dist
                movements.append(
                    DiskMovement(
                        step_number=step_idx,
                        from_cylinder=current_pos,
                        to_cylinder=req,
                        distance=dist,
                        movement_type=MovementType.SERVICE,
                        is_service=True,
                        description=f"Serviced request at cylinder {req} (post-jump moving left)",
                    )
                )
                service_order.append(req)
                full_path.append(req)
                current_pos = req
                step_idx += 1

    req_count = len(service_order)
    avg_movement = total_movement / req_count if req_count > 0 else 0.0

    return DiskResult(
        algorithm_name="C-LOOK",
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
