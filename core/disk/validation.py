"""Input validation for Disk Scheduling simulator in PRIME OS."""

from typing import List, Tuple
from core.disk.models import DiskConfig, Direction


class DiskValidationError(ValueError):
    """Raised when disk scheduling configuration is invalid."""


def validate_disk_config(config: DiskConfig) -> None:
    """Validate a DiskConfig instance.

    Checks:
    - min_cylinder < max_cylinder
    - min_cylinder >= 0
    - initial_head within [min_cylinder, max_cylinder]
    - all requests are integers within [min_cylinder, max_cylinder]
    - direction is valid Direction enum

    Raises DiskValidationError on failure.
    """
    if not isinstance(config.min_cylinder, int) or not isinstance(config.max_cylinder, int):
        raise DiskValidationError("Disk cylinder bounds must be integer numbers.")

    if config.min_cylinder < 0:
        raise DiskValidationError(f"Minimum cylinder ({config.min_cylinder}) cannot be negative.")

    if config.min_cylinder >= config.max_cylinder:
        raise DiskValidationError(
            f"Minimum cylinder ({config.min_cylinder}) must be strictly less than "
            f"maximum cylinder ({config.max_cylinder})."
        )

    if not isinstance(config.initial_head, int):
        raise DiskValidationError("Initial head position must be an integer.")

    if not (config.min_cylinder <= config.initial_head <= config.max_cylinder):
        raise DiskValidationError(
            f"Initial head position ({config.initial_head}) is out of disk bounds "
            f"[{config.min_cylinder}, {config.max_cylinder}]."
        )

    for i, req in enumerate(config.requests):
        if not isinstance(req, int):
            raise DiskValidationError(f"Request at index {i} ({req}) is not an integer.")
        if not (config.min_cylinder <= req <= config.max_cylinder):
            raise DiskValidationError(
                f"Request {req} at index {i} is out of disk bounds "
                f"[{config.min_cylinder}, {config.max_cylinder}]."
            )

    if not isinstance(config.direction, Direction):
        raise DiskValidationError(f"Invalid direction '{config.direction}'. Must be Direction enum.")


def parse_request_string(raw: str, min_cyl: int, max_cyl: int) -> List[int]:
    """Parse comma or whitespace-separated cylinder requests into integer list.

    Raises DiskValidationError on formatting or range errors.
    """
    if not raw or not raw.strip():
        return []

    tokens = raw.replace(";", ",").replace("\n", " ").split(",")
    result: List[int] = []

    for token in tokens:
        for sub in token.strip().split():
            sub_clean = sub.strip()
            if not sub_clean:
                continue
            try:
                val = int(sub_clean)
            except ValueError:
                raise DiskValidationError(f"Invalid request token '{sub_clean}'. Must be an integer cylinder number.")

            if not (min_cyl <= val <= max_cyl):
                raise DiskValidationError(
                    f"Cylinder request {val} is outside valid range [{min_cyl}, {max_cyl}]."
                )
            result.append(val)

    return result
