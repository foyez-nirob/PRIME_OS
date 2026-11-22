"""Circular SCAN (C-SCAN) Disk Scheduling Algorithm."""

from typing import List
from core.disk.models import DiskConfig, DiskResult, DiskMovement, MovementType, Direction
from core.disk.validation import validate_disk_config


def schedule_c_scan(config: DiskConfig) -> DiskResult:
    """Execute C-SCAN (Circular SCAN) disk scheduling.

    The head sweeps in one direction to the disk boundary, servicing requests.
    Upon reaching the boundary, it wraps around to the opposite boundary without
    servicing requests, then resumes servicing in the initial direction.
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
            algorithm_name="C-SCAN",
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

        # 2. If requests remain on the left, move to max boundary, wrap to min boundary
        if left_reqs:
            if current_pos != config.max_cylinder:
                dist = abs(config.max_cylinder - current_pos)
                total_movement += dist
                movements.append(
                    DiskMovement(
                        step_number=step_idx,
                        from_cylinder=current_pos,
                        to_cylinder=config.max_cylinder,
                        distance=dist,
                        movement_type=MovementType.BOUNDARY,
                        is_service=False,
                        description=f"Reached upper boundary at cylinder {config.max_cylinder}",
                    )
                )
                full_path.append(config.max_cylinder)
                current_pos = config.max_cylinder
                step_idx += 1

            # Wraparound jump from max_cylinder to min_cylinder
            wrap_dist = abs(config.max_cylinder - config.min_cylinder)
            total_movement += wrap_dist
            movements.append(
                DiskMovement(
                    step_number=step_idx,
                    from_cylinder=current_pos,
                    to_cylinder=config.min_cylinder,
                    distance=wrap_dist,
                    movement_type=MovementType.WRAPAROUND,
                    is_service=False,
                    description=f"Wraparound jump from cylinder {config.max_cylinder} to {config.min_cylinder} without servicing",
                )
            )
            full_path.append(config.min_cylinder)
            current_pos = config.min_cylinder
            step_idx += 1

            # 3. Continue moving right from min_cylinder servicing remaining requests (ascending)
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
                        description=f"Serviced request at cylinder {req} (post-wraparound moving right)",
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

        # 2. If requests remain on the right, move to min boundary, wrap to max boundary
        if right_reqs:
            if current_pos != config.min_cylinder:
                dist = abs(current_pos - config.min_cylinder)
                total_movement += dist
                movements.append(
                    DiskMovement(
                        step_number=step_idx,
                        from_cylinder=current_pos,
                        to_cylinder=config.min_cylinder,
                        distance=dist,
                        movement_type=MovementType.BOUNDARY,
                        is_service=False,
                        description=f"Reached lower boundary at cylinder {config.min_cylinder}",
                    )
                )
                full_path.append(config.min_cylinder)
                current_pos = config.min_cylinder
                step_idx += 1

            # Wraparound jump from min_cylinder to max_cylinder
            wrap_dist = abs(config.max_cylinder - config.min_cylinder)
            total_movement += wrap_dist
            movements.append(
                DiskMovement(
                    step_number=step_idx,
                    from_cylinder=current_pos,
                    to_cylinder=config.max_cylinder,
                    distance=wrap_dist,
                    movement_type=MovementType.WRAPAROUND,
                    is_service=False,
                    description=f"Wraparound jump from cylinder {config.min_cylinder} to {config.max_cylinder} without servicing",
                )
            )
            full_path.append(config.max_cylinder)
            current_pos = config.max_cylinder
            step_idx += 1

            # 3. Continue moving left from max_cylinder servicing remaining requests (descending)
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
                        description=f"Serviced request at cylinder {req} (post-wraparound moving left)",
                    )
                )
                service_order.append(req)
                full_path.append(req)
                current_pos = req
                step_idx += 1

    req_count = len(service_order)
    avg_movement = total_movement / req_count if req_count > 0 else 0.0

    return DiskResult(
        algorithm_name="C-SCAN",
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
