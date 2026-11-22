"""Banker's Algorithm — safety check and resource request evaluation for PRIME OS."""

import copy
from typing import List, Tuple, Optional
from core.deadlock.models import (
    BankersState,
    SafetyResult,
    SafetyStep,
    RequestResult,
)


class BankersAlgorithm:
    """Implements the Banker's safety algorithm and resource request protocol."""

    @staticmethod
    def check_safety(state: BankersState) -> SafetyResult:
        """Run the Banker's safety algorithm on the given state.

        Returns a SafetyResult with:
        - is_safe: True if a safe sequence exists
        - safe_sequence: one valid ordering of all processes
        - steps: detailed per-step execution trace
        - unfinished_processes: list of processes that could not be scheduled (if unsafe)
        """
        n = len(state.process_names)
        m = len(state.resource_names)

        # Work = copy of Available
        work: List[int] = list(state.available)
        finish: List[bool] = [False] * n
        safe_sequence: List[str] = []
        steps: List[SafetyStep] = []
        step_number = 0

        while True:
            # Find an unfinished process whose Need <= Work (all dimensions)
            found = False
            for i in range(n):
                if finish[i]:
                    continue
                need_i = state.need[i]
                if all(need_i[j] <= work[j] for j in range(m)):
                    # This process can proceed
                    step_number += 1
                    work_before = list(work)
                    work_after = [work[j] + state.allocation[i][j] for j in range(m)]

                    explanation = (
                        f"{state.process_names[i]} can execute: "
                        f"Need={need_i} ≤ Work={work_before}. "
                        f"Work becomes {work_after} after releasing its allocation {state.allocation[i]}."
                    )

                    steps.append(SafetyStep(
                        step_number=step_number,
                        process_name=state.process_names[i],
                        work_before=work_before,
                        need_checked=list(need_i),
                        allocation_added=list(state.allocation[i]),
                        work_after=work_after,
                        can_execute=True,
                        explanation=explanation,
                    ))

                    work = work_after
                    finish[i] = True
                    safe_sequence.append(state.process_names[i])
                    found = True
                    break  # Restart scan from P0

            if not found:
                break

        all_finished = all(finish)
        unfinished = [state.process_names[i] for i in range(n) if not finish[i]]

        if all_finished:
            explanation = (
                f"System is in a SAFE state. "
                f"Safe sequence found: {' → '.join(safe_sequence)}."
            )
        else:
            explanation = (
                f"System is in an UNSAFE state. "
                f"Processes {unfinished} cannot be scheduled with available resources. "
                f"This does NOT guarantee a deadlock has occurred, but the state is not provably safe."
            )

        return SafetyResult(
            is_safe=all_finished,
            safe_sequence=safe_sequence,
            final_work=work,
            steps=steps,
            unfinished_processes=unfinished,
            explanation=explanation,
        )

    @staticmethod
    def evaluate_request(
        state: BankersState,
        process_index: int,
        request: List[int],
    ) -> RequestResult:
        """Evaluate a resource request using Banker's resource-request algorithm.

        Steps:
          1. Validate request <= Need[i]
          2. Validate request <= Available
          3. Pretend-allocate
          4. Run safety algorithm on provisional state
          5. Approve/reject based on safety result, restore on reject

        Returns a RequestResult with approval decision and reason.
        """
        n = len(state.process_names)
        m = len(state.resource_names)
        process_name = state.process_names[process_index]
        need_i = state.need[process_index]

        # Step 1 — Request must not exceed Need
        if any(request[j] > need_i[j] for j in range(m)):
            return RequestResult(
                approved=False,
                process_name=process_name,
                request=list(request),
                reason=(
                    f"Request {request} exceeds {process_name}'s declared Need {need_i}. "
                    f"A process cannot request more resources than its stated maximum remaining need."
                ),
                resulting_safe_sequence=[],
            )

        # Step 2 — Resources must be available
        if any(request[j] > state.available[j] for j in range(m)):
            return RequestResult(
                approved=False,
                process_name=process_name,
                request=list(request),
                reason=(
                    f"Request {request} exceeds currently Available {state.available}. "
                    f"{process_name} must wait until sufficient resources are released."
                ),
                resulting_safe_sequence=[],
            )

        # Step 3 — Provisional allocation (deep copy so original is never corrupted)
        provisional = BankersState(
            process_names=list(state.process_names),
            resource_names=list(state.resource_names),
            total=list(state.total),
            allocation=[list(row) for row in state.allocation],
            maximum=[list(row) for row in state.maximum],
            need=[list(row) for row in state.need],
            available=list(state.available),
        )

        for j in range(m):
            provisional.available[j] -= request[j]
            provisional.allocation[process_index][j] += request[j]
            provisional.need[process_index][j] -= request[j]

        # Step 4 — Safety check on provisional state
        safety = BankersAlgorithm.check_safety(provisional)

        if safety.is_safe:
            return RequestResult(
                approved=True,
                process_name=process_name,
                request=list(request),
                reason=(
                    f"Request {request} from {process_name} is APPROVED. "
                    f"The resulting state is safe with sequence: {' → '.join(safety.safe_sequence)}."
                ),
                resulting_safe_sequence=safety.safe_sequence,
                resulting_state=provisional,
            )
        else:
            # Reject — do not modify original state
            return RequestResult(
                approved=False,
                process_name=process_name,
                request=list(request),
                reason=(
                    f"Request {request} from {process_name} is DENIED. "
                    f"Granting this request would lead to an unsafe state. "
                    f"Original state has been fully restored. "
                    f"Unschedulable processes in provisional state: {safety.unfinished_processes}."
                ),
                resulting_safe_sequence=[],
            )
