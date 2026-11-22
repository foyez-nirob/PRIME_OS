"""Resource Manager — maintains Banker's Algorithm state and validates operations."""

import copy
from typing import List, Optional, Tuple
from core.deadlock.models import (
    ResourceConfig,
    BankersState,
    SafetyResult,
    RequestResult,
    ReleaseResult,
)
from core.deadlock.bankers_algorithm import BankersAlgorithm


class ResourceManagerError(ValueError):
    """Raised when a resource manager operation is invalid."""


class ResourceManager:
    """Manages the complete Banker's Algorithm resource state.

    Responsibilities:
    - Maintain consistent matrix dimensions
    - Calculate Need and Available vectors
    - Validate all inputs before state mutation
    - Apply approved allocations and releases
    """

    # Classic textbook example (Silberschatz OS Concepts)
    STANDARD_EXAMPLE = ResourceConfig(
        process_names=["P0", "P1", "P2", "P3", "P4"],
        resource_names=["A", "B", "C"],
        total=[10, 5, 7],
        allocation=[
            [0, 1, 0],
            [2, 0, 0],
            [3, 0, 2],
            [2, 1, 1],
            [0, 0, 2],
        ],
        maximum=[
            [7, 5, 3],
            [3, 2, 2],
            [9, 0, 2],
            [2, 2, 2],
            [4, 3, 3],
        ],
    )

    def __init__(self) -> None:
        self._state: Optional[BankersState] = None

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------

    def configure(self, config: ResourceConfig) -> None:
        """Build and validate a new BankersState from a ResourceConfig.

        Raises ResourceManagerError on any validation failure.
        """
        self._validate_config(config)
        need = self._calculate_need(config.maximum, config.allocation)
        available = self._calculate_available(config.total, config.allocation)
        self._state = BankersState(
            process_names=list(config.process_names),
            resource_names=list(config.resource_names),
            total=list(config.total),
            allocation=[list(row) for row in config.allocation],
            maximum=[list(row) for row in config.maximum],
            need=need,
            available=available,
        )

    def load_standard_example(self) -> None:
        """Load the classic five-process, three-resource textbook example."""
        self.configure(self.STANDARD_EXAMPLE)

    def reset(self) -> None:
        """Clear all state."""
        self._state = None

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    @property
    def state(self) -> BankersState:
        """Return the current state. Raises if not configured."""
        if self._state is None:
            raise ResourceManagerError("No resource configuration loaded. Call configure() first.")
        return self._state

    @property
    def is_configured(self) -> bool:
        return self._state is not None

    # ------------------------------------------------------------------
    # Operations
    # ------------------------------------------------------------------

    def check_safety(self) -> SafetyResult:
        """Run the safety algorithm on the current state."""
        return BankersAlgorithm.check_safety(self.state)

    def request_resources(self, process_name: str, request: List[int]) -> RequestResult:
        """Evaluate a resource request for the named process.

        If approved, the internal state is updated to reflect the allocation.
        If denied, the internal state remains unchanged.
        """
        state = self.state
        idx = self._process_index(process_name)
        m = state.num_resources

        if len(request) != m:
            raise ResourceManagerError(
                f"Request vector length {len(request)} does not match resource count {m}."
            )
        if any(r < 0 for r in request):
            raise ResourceManagerError("Request values cannot be negative.")

        result = BankersAlgorithm.evaluate_request(state, idx, request)
        if result.approved and result.resulting_state is not None:
            self._state = result.resulting_state
        return result

    def release_resources(self, process_name: str, release: List[int]) -> ReleaseResult:
        """Release resources held by a process.

        Updates Allocation, Need, and Available if valid.
        Runs a new safety check after release.
        """
        state = self.state
        idx = self._process_index(process_name)
        m = state.num_resources

        if len(release) != m:
            raise ResourceManagerError(
                f"Release vector length {len(release)} does not match resource count {m}."
            )
        if any(r < 0 for r in release):
            return ReleaseResult(
                success=False,
                process_name=process_name,
                released=list(release),
                reason="Release values cannot be negative.",
                new_available=list(state.available),
            )
        alloc_i = state.allocation[idx]
        for j in range(m):
            if release[j] > alloc_i[j]:
                return ReleaseResult(
                    success=False,
                    process_name=process_name,
                    released=list(release),
                    reason=(
                        f"Cannot release {release[j]} units of {state.resource_names[j]}: "
                        f"{process_name} only holds {alloc_i[j]} units."
                    ),
                    new_available=list(state.available),
                )

        # Apply release
        for j in range(m):
            state.allocation[idx][j] -= release[j]
            state.need[idx][j] += release[j]
            state.available[j] += release[j]

        safety = BankersAlgorithm.check_safety(state)
        return ReleaseResult(
            success=True,
            process_name=process_name,
            released=list(release),
            reason=f"Resources {release} released from {process_name}. State is {'SAFE' if safety.is_safe else 'UNSAFE'}.",
            new_available=list(state.available),
            safety_result=safety,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _process_index(self, process_name: str) -> int:
        try:
            return self.state.process_names.index(process_name)
        except ValueError:
            raise ResourceManagerError(f"Process '{process_name}' not found in current configuration.")

    @staticmethod
    def _calculate_need(maximum: List[List[int]], allocation: List[List[int]]) -> List[List[int]]:
        """Need[i][j] = Maximum[i][j] - Allocation[i][j]."""
        n = len(maximum)
        m = len(maximum[0]) if maximum else 0
        return [[maximum[i][j] - allocation[i][j] for j in range(m)] for i in range(n)]

    @staticmethod
    def _calculate_available(total: List[int], allocation: List[List[int]]) -> List[int]:
        """Available[j] = Total[j] - sum_i(Allocation[i][j])."""
        m = len(total)
        n = len(allocation)
        return [total[j] - sum(allocation[i][j] for i in range(n)) for j in range(m)]

    @staticmethod
    def _validate_config(config: ResourceConfig) -> None:
        """Validate ResourceConfig for consistency and correctness."""
        n = config.num_processes
        m = config.num_resources

        if n == 0:
            raise ResourceManagerError("At least one process is required.")
        if m == 0:
            raise ResourceManagerError("At least one resource type is required.")
        if len(set(config.process_names)) != n:
            raise ResourceManagerError("Process names must be unique.")
        if len(set(config.resource_names)) != m:
            raise ResourceManagerError("Resource names must be unique.")
        if any(name == "" for name in config.process_names):
            raise ResourceManagerError("Process names cannot be empty.")
        if any(name == "" for name in config.resource_names):
            raise ResourceManagerError("Resource names cannot be empty.")

        if len(config.total) != m:
            raise ResourceManagerError(
                f"Total vector length {len(config.total)} must equal resource count {m}."
            )
        if any(t < 0 for t in config.total):
            raise ResourceManagerError("Total resource instances cannot be negative.")

        if len(config.allocation) != n:
            raise ResourceManagerError(
                f"Allocation matrix has {len(config.allocation)} rows, expected {n}."
            )
        if len(config.maximum) != n:
            raise ResourceManagerError(
                f"Maximum matrix has {len(config.maximum)} rows, expected {n}."
            )

        for i, row in enumerate(config.allocation):
            if len(row) != m:
                raise ResourceManagerError(
                    f"Allocation row {i} has {len(row)} columns, expected {m}."
                )
            if any(v < 0 for v in row):
                raise ResourceManagerError(
                    f"Allocation values cannot be negative (row {i}: {row})."
                )

        for i, row in enumerate(config.maximum):
            if len(row) != m:
                raise ResourceManagerError(
                    f"Maximum row {i} has {len(row)} columns, expected {m}."
                )
            if any(v < 0 for v in row):
                raise ResourceManagerError(
                    f"Maximum values cannot be negative (row {i}: {row})."
                )

        for i in range(n):
            for j in range(m):
                if config.allocation[i][j] > config.maximum[i][j]:
                    raise ResourceManagerError(
                        f"Allocation[{i}][{j}]={config.allocation[i][j]} exceeds "
                        f"Maximum[{i}][{j}]={config.maximum[i][j]} for process {config.process_names[i]}."
                    )

        # Check total allocated <= total available for each resource
        for j in range(m):
            total_alloc = sum(config.allocation[i][j] for i in range(n))
            if total_alloc > config.total[j]:
                raise ResourceManagerError(
                    f"Total allocated for resource {config.resource_names[j]} "
                    f"({total_alloc}) exceeds total instances ({config.total[j]})."
                )
