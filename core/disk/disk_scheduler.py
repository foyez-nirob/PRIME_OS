"""DiskScheduler coordinator and multi-algorithm comparison engine."""

from typing import Dict, List, Callable
from core.disk.models import DiskConfig, DiskResult, Direction
from core.disk.fcfs import schedule_fcfs
from core.disk.sstf import schedule_sstf
from core.disk.scan import schedule_scan
from core.disk.c_scan import schedule_c_scan
from core.disk.look import schedule_look
from core.disk.c_look import schedule_c_look
from core.disk.validation import DiskValidationError, validate_disk_config


class DiskScheduler:
    """Coordinator for disk scheduling simulation and algorithm comparison."""

    ALGORITHMS: Dict[str, Callable[[DiskConfig], DiskResult]] = {
        "FCFS": schedule_fcfs,
        "SSTF": schedule_sstf,
        "SCAN": schedule_scan,
        "C-SCAN": schedule_c_scan,
        "LOOK": schedule_look,
        "C-LOOK": schedule_c_look,
    }

    ALGORITHM_DESCRIPTIONS: Dict[str, str] = {
        "FCFS": "First-Come, First-Served: Services I/O requests strictly in arrival order. Simplest approach, but may result in excessive head travel.",
        "SSTF": "Shortest Seek Time First: Selects the pending request closest to the current head position. Minimizes average seek time but can lead to starvation.",
        "SCAN": "Elevator Algorithm: Sweeps across cylinders in one direction servicing requests until the disk boundary, then reverses direction to service remaining requests.",
        "C-SCAN": "Circular SCAN: Sweeps across cylinders in one direction to the boundary, then jumps directly to the opposite boundary and resumes in the initial direction.",
        "LOOK": "LOOK Algorithm: Sweeps in the active direction only as far as the furthest pending request, then reverses without travelling to unused physical boundaries.",
        "C-LOOK": "Circular LOOK: Sweeps in the active direction to the last request, then jumps directly to the furthest pending request at the opposite end without touching boundaries.",
    }

    STANDARD_EXAMPLE = DiskConfig(
        min_cylinder=0,
        max_cylinder=199,
        initial_head=53,
        requests=[98, 183, 37, 122, 14, 124, 65, 67],
        direction=Direction.RIGHT,
    )

    @classmethod
    def run(cls, algorithm: str, config: DiskConfig) -> DiskResult:
        """Execute a specific algorithm on the given configuration."""
        algo_upper = algorithm.strip().upper()
        if algo_upper not in cls.ALGORITHMS:
            raise DiskValidationError(
                f"Unknown algorithm '{algorithm}'. Available algorithms: {list(cls.ALGORITHMS.keys())}"
            )
        return cls.ALGORITHMS[algo_upper](config)

    @classmethod
    def compare_all(cls, config: DiskConfig) -> Dict[str, DiskResult]:
        """Execute all six algorithms independently using an identical configuration clone.

        Does not mutate the input configuration.
        """
        validate_disk_config(config)
        results: Dict[str, DiskResult] = {}
        for name, func in cls.ALGORITHMS.items():
            # Pass clean copy of config
            cfg_clone = DiskConfig(
                min_cylinder=config.min_cylinder,
                max_cylinder=config.max_cylinder,
                initial_head=config.initial_head,
                requests=list(config.requests),
                direction=config.direction,
            )
            results[name] = func(cfg_clone)
        return results
