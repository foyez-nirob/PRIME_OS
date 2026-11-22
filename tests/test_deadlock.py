"""Unit tests for Deadlock Avoidance — Banker's Algorithm in PRIME OS."""

import unittest
from core.deadlock.models import ResourceConfig, BankersState
from core.deadlock.resource_manager import ResourceManager, ResourceManagerError
from core.deadlock.bankers_algorithm import BankersAlgorithm


def _make_state(
    allocation: list,
    maximum: list,
    total: list,
    process_names: list = None,
    resource_names: list = None,
) -> BankersState:
    """Helper to construct a BankersState directly."""
    n = len(allocation)
    m = len(total)
    pnames = process_names or [f"P{i}" for i in range(n)]
    rnames = resource_names or [chr(65 + j) for j in range(m)]
    need = [[maximum[i][j] - allocation[i][j] for j in range(m)] for i in range(n)]
    available = [total[j] - sum(allocation[i][j] for i in range(n)) for j in range(m)]
    return BankersState(
        process_names=pnames,
        resource_names=rnames,
        total=total,
        allocation=allocation,
        maximum=maximum,
        need=need,
        available=available,
    )


class TestBankersAlgorithm(unittest.TestCase):
    """Test suite for Banker's Algorithm — 26 required tests."""

    def _make_rm(self) -> ResourceManager:
        """Return a ResourceManager configured with the standard 5-process example."""
        rm = ResourceManager()
        rm.load_standard_example()
        return rm

    # 1. Correct Need matrix calculation
    def test_01_need_matrix_calculation(self) -> None:
        rm = self._make_rm()
        s = rm.state
        # P0: max=[7,5,3], alloc=[0,1,0] => need=[7,4,3]
        self.assertEqual(s.need[0], [7, 4, 3])
        self.assertEqual(s.need[1], [1, 2, 2])
        self.assertEqual(s.need[2], [6, 0, 0])
        self.assertEqual(s.need[3], [0, 1, 1])
        self.assertEqual(s.need[4], [4, 3, 1])

    # 2. Correct Available vector calculation
    def test_02_available_vector(self) -> None:
        rm = self._make_rm()
        s = rm.state
        # Total=[10,5,7], sum alloc per column=[7,2,5] => avail=[3,3,2]
        self.assertEqual(s.available, [3, 3, 2])

    # 3. Standard safe example — is_safe
    def test_03_standard_safe_example(self) -> None:
        rm = self._make_rm()
        result = rm.check_safety()
        self.assertTrue(result.is_safe)

    # 4. Correct safe sequence for standard example
    def test_04_correct_safe_sequence(self) -> None:
        rm = self._make_rm()
        result = rm.check_safety()
        self.assertTrue(result.is_safe)
        # Verify that the returned sequence is a valid safe sequence
        seq = result.safe_sequence
        self.assertEqual(len(seq), 5)
        # One valid sequence is P1->P3->P4->P0->P2
        # Verify by simulating the Work vector
        s = rm.state
        work = list(s.available)
        idx_map = {name: i for i, name in enumerate(s.process_names)}
        for pname in seq:
            i = idx_map[pname]
            need_i = s.need[i]
            self.assertTrue(all(need_i[j] <= work[j] for j in range(s.num_resources)),
                            f"{pname} could not execute with Work={work}, Need={need_i}")
            work = [work[j] + s.allocation[i][j] for j in range(s.num_resources)]

    # 5. Unsafe state detection
    def test_05_unsafe_state_detection(self) -> None:
        # Reduce available to [0,0,0] which should make state unsafe
        state = _make_state(
            allocation=[[1, 0], [0, 1]],
            maximum=[[2, 1], [1, 2]],
            total=[2, 2],
        )
        # Override available to trigger unsafe
        state.available = [0, 0]
        result = BankersAlgorithm.check_safety(state)
        self.assertFalse(result.is_safe)

    # 6. No eligible process — all Need > Work
    def test_06_no_eligible_process(self) -> None:
        state = _make_state(
            allocation=[[1, 0]],
            maximum=[[5, 5]],
            total=[2, 1],
        )
        state.available = [0, 0]
        result = BankersAlgorithm.check_safety(state)
        self.assertFalse(result.is_safe)
        self.assertEqual(result.unfinished_processes, ["P0"])

    # 7. Multiple resource types
    def test_07_multiple_resource_types(self) -> None:
        state = _make_state(
            allocation=[[1, 2, 1]],
            maximum=[[2, 3, 2]],
            total=[3, 4, 3],
        )
        result = BankersAlgorithm.check_safety(state)
        self.assertTrue(result.is_safe)

    # 8. Multiple processes
    def test_08_multiple_processes(self) -> None:
        rm = self._make_rm()
        result = rm.check_safety()
        self.assertEqual(len(result.safe_sequence), 5)

    # 9. Zero allocation
    def test_09_zero_allocation(self) -> None:
        state = _make_state(
            allocation=[[0, 0, 0]],
            maximum=[[2, 2, 2]],
            total=[5, 5, 5],
        )
        result = BankersAlgorithm.check_safety(state)
        self.assertTrue(result.is_safe)
        self.assertEqual(result.safe_sequence, ["P0"])

    # 10. Zero need (process is finished)
    def test_10_zero_need(self) -> None:
        state = _make_state(
            allocation=[[2, 2]],
            maximum=[[2, 2]],  # need = [0,0]
            total=[2, 2],
        )
        result = BankersAlgorithm.check_safety(state)
        self.assertTrue(result.is_safe)

    # 11. Work updated correctly after process executes
    def test_11_work_updated_after_process(self) -> None:
        state = _make_state(
            allocation=[[1, 0], [0, 1]],
            maximum=[[1, 1], [1, 2]],
            total=[2, 3],
        )
        result = BankersAlgorithm.check_safety(state)
        self.assertTrue(result.is_safe)
        # Final Work must equal Total (all resources returned)
        self.assertEqual(result.final_work, [2, 3])

    # 12. Negative allocation rejection
    def test_12_negative_allocation_rejection(self) -> None:
        config = ResourceConfig(
            process_names=["P0"],
            resource_names=["A"],
            total=[5],
            allocation=[[-1]],
            maximum=[[3]],
        )
        rm = ResourceManager()
        with self.assertRaises(ResourceManagerError):
            rm.configure(config)

    # 13. Allocation greater than Maximum rejection
    def test_13_allocation_exceeds_maximum(self) -> None:
        config = ResourceConfig(
            process_names=["P0"],
            resource_names=["A"],
            total=[5],
            allocation=[[4]],  # exceeds maximum[0][0]=2
            maximum=[[2]],
        )
        rm = ResourceManager()
        with self.assertRaises(ResourceManagerError):
            rm.configure(config)

    # 14. Invalid matrix dimensions
    def test_14_invalid_matrix_dimensions(self) -> None:
        config = ResourceConfig(
            process_names=["P0", "P1"],
            resource_names=["A", "B"],
            total=[5, 5],
            allocation=[[1, 0]],  # Only 1 row, should be 2
            maximum=[[2, 2], [3, 3]],
        )
        rm = ResourceManager()
        with self.assertRaises(ResourceManagerError):
            rm.configure(config)

    # 15. Duplicate resource names
    def test_15_duplicate_resource_names(self) -> None:
        config = ResourceConfig(
            process_names=["P0"],
            resource_names=["A", "A"],
            total=[5, 5],
            allocation=[[1, 1]],
            maximum=[[3, 3]],
        )
        rm = ResourceManager()
        with self.assertRaises(ResourceManagerError):
            rm.configure(config)

    # 16. Duplicate process IDs
    def test_16_duplicate_process_ids(self) -> None:
        config = ResourceConfig(
            process_names=["P0", "P0"],
            resource_names=["A"],
            total=[5],
            allocation=[[1], [1]],
            maximum=[[3], [3]],
        )
        rm = ResourceManager()
        with self.assertRaises(ResourceManagerError):
            rm.configure(config)

    # 17. Total resource inconsistency (over-allocated)
    def test_17_total_resource_inconsistency(self) -> None:
        config = ResourceConfig(
            process_names=["P0", "P1"],
            resource_names=["A"],
            total=[3],
            allocation=[[2], [2]],  # sum=4 > total=3
            maximum=[[3], [3]],
        )
        rm = ResourceManager()
        with self.assertRaises(ResourceManagerError):
            rm.configure(config)

    # 18. Request greater than Need
    def test_18_request_exceeds_need(self) -> None:
        rm = self._make_rm()
        # P0 need=[7,4,3], request more than need
        result = rm.request_resources("P0", [8, 0, 0])
        self.assertFalse(result.approved)
        self.assertIn("Need", result.reason)

    # 19. Request greater than Available (and > Need too in original test — fix to pure availability test)
    def test_19_request_exceeds_available(self) -> None:
        rm = self._make_rm()
        # P0 need=[7,4,3], available=[3,3,2]. Request [3,0,0] is within need but <=available.
        # Let's make a request that is within need but exceeds available:
        # P2 need=[6,0,0], available=[3,3,2] — request [5,0,0] exceeds available[0]=3
        result = rm.request_resources("P2", [5, 0, 0])
        # [5,0,0] > available[0]=3 so should be rejected
        self.assertFalse(result.approved)
        self.assertIn("Available", result.reason)

    # 20. Request that produces a safe state
    def test_20_request_produces_safe_state(self) -> None:
        rm = self._make_rm()
        # P1 need=[1,2,2], available=[3,3,2] => requesting [1,0,0] should be safe
        result = rm.request_resources("P1", [1, 0, 0])
        self.assertTrue(result.approved)
        self.assertTrue(len(result.resulting_safe_sequence) > 0)

    # 21. Request that produces unsafe state
    def test_21_request_produces_unsafe_state(self) -> None:
        # Three processes, two resources. Total=[3,2], Available=[1,1]
        # Alloc: P0=[1,0], P1=[0,1], P2=[1,0]
        # Max:   P0=[2,2], P1=[1,2], P2=[2,1]
        # Need:  P0=[1,2], P1=[1,1], P2=[1,1]
        # P0 requests [1,1]: avail becomes [0,0]
        # P0 new alloc=[2,1]/need=[0,1]. Work=[0,0].
        # P0 need=[0,1]>[0,0], P1 need=[1,1]>[0,0], P2 need=[1,1]>[0,0] -> UNSAFE
        rm = ResourceManager()
        config = ResourceConfig(
            process_names=["P0", "P1", "P2"],
            resource_names=["A", "B"],
            total=[3, 2],
            allocation=[[1, 0], [0, 1], [1, 0]],
            maximum=[[2, 2], [1, 2], [2, 1]],
        )
        rm.configure(config)
        result = rm.request_resources("P0", [1, 1])
        self.assertFalse(result.approved)

    # 22. Unsafe request rollback — state unchanged
    def test_22_unsafe_request_rollback(self) -> None:
        # Same scenario as test_21; verify state is rolled back after denial
        rm = ResourceManager()
        config = ResourceConfig(
            process_names=["P0", "P1", "P2"],
            resource_names=["A", "B"],
            total=[3, 2],
            allocation=[[1, 0], [0, 1], [1, 0]],
            maximum=[[2, 2], [1, 2], [2, 1]],
        )
        rm.configure(config)
        original_alloc = [list(row) for row in rm.state.allocation]
        original_avail = list(rm.state.available)
        result = rm.request_resources("P0", [1, 1])
        self.assertFalse(result.approved)
        self.assertEqual(rm.state.allocation, original_alloc)
        self.assertEqual(rm.state.available, original_avail)

    # 23. Insufficient availability does not modify state
    def test_23_insufficient_availability_no_modify(self) -> None:
        rm = self._make_rm()
        original_avail = list(rm.state.available)
        original_alloc = [list(row) for row in rm.state.allocation]
        # Request more than available
        rm.request_resources("P1", [4, 0, 0])
        self.assertEqual(rm.state.available, original_avail)
        self.assertEqual(rm.state.allocation, original_alloc)

    # 24. Valid resource release
    def test_24_valid_resource_release(self) -> None:
        rm = self._make_rm()
        s = rm.state
        old_avail = list(s.available)
        result = rm.release_resources("P1", [1, 0, 0])
        self.assertTrue(result.success)
        # Available should have increased
        self.assertEqual(rm.state.available[0], old_avail[0] + 1)

    # 25. Releasing more than allocated is rejected
    def test_25_release_too_much_rejected(self) -> None:
        rm = self._make_rm()
        # P2 holds [3,0,2] for resource A; try to release 5 of A
        result = rm.release_resources("P2", [5, 0, 0])
        self.assertFalse(result.success)
        self.assertIn("only holds", result.reason)

    # 26. Safety check after resource release
    def test_26_safety_after_release(self) -> None:
        rm = self._make_rm()
        result = rm.release_resources("P1", [1, 0, 0])
        self.assertTrue(result.success)
        self.assertIsNotNone(result.safety_result)
        # State should still be safe
        self.assertTrue(result.safety_result.is_safe)


if __name__ == "__main__":
    unittest.main()
