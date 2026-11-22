"""Unit tests for Disk Scheduling module in PRIME OS."""

import unittest
from core.disk.models import (
    DiskConfig,
    Direction,
    MovementType,
    DiskResult,
)
from core.disk.validation import DiskValidationError, validate_disk_config, parse_request_string
from core.disk.fcfs import schedule_fcfs
from core.disk.sstf import schedule_sstf
from core.disk.scan import schedule_scan
from core.disk.c_scan import schedule_c_scan
from core.disk.look import schedule_look
from core.disk.c_look import schedule_c_look
from core.disk.disk_scheduler import DiskScheduler


class TestDiskScheduling(unittest.TestCase):
    """Comprehensive test suite for all 6 disk scheduling algorithms and validations."""

    def setUp(self) -> None:
        # Standard textbook example
        self.std_config = DiskConfig(
            min_cylinder=0,
            max_cylinder=199,
            initial_head=53,
            requests=[98, 183, 37, 122, 14, 124, 65, 67],
            direction=Direction.RIGHT,
        )

    # 1. FCFS Service Order
    def test_01_fcfs_service_order(self) -> None:
        res = schedule_fcfs(self.std_config)
        expected_order = [98, 183, 37, 122, 14, 124, 65, 67]
        self.assertEqual(res.service_order, expected_order)

    # 2. FCFS Total Movement
    def test_02_fcfs_total_movement(self) -> None:
        res = schedule_fcfs(self.std_config)
        # 45 + 85 + 146 + 85 + 108 + 110 + 59 + 2 = 640
        self.assertEqual(res.total_movement, 640)
        self.assertEqual(res.requests_serviced, 8)
        self.assertAlmostEqual(res.average_movement, 640 / 8, places=2)

    # 3. SSTF Nearest-Request Selection
    def test_03_sstf_nearest_selection(self) -> None:
        res = schedule_sstf(self.std_config)
        expected_order = [65, 67, 37, 14, 98, 122, 124, 183]
        self.assertEqual(res.service_order, expected_order)
        # Total movement: 12 + 2 + 30 + 23 + 84 + 24 + 2 + 59 = 236
        self.assertEqual(res.total_movement, 236)

    # 4. SSTF Deterministic Tie-Breaking (lower cylinder chosen)
    def test_04_sstf_deterministic_tie_breaking(self) -> None:
        # Head at 50, requests at 40 and 60 (both distance 10)
        config = DiskConfig(
            min_cylinder=0,
            max_cylinder=100,
            initial_head=50,
            requests=[60, 40],
            direction=Direction.RIGHT,
        )
        res = schedule_sstf(config)
        # Should pick 40 first due to lower cylinder number
        self.assertEqual(res.service_order[0], 40)
        self.assertEqual(res.service_order[1], 60)

    # 5. SCAN Movement in Both Directions
    def test_05_scan_both_directions(self) -> None:
        # Right direction
        res_r = schedule_scan(self.std_config)
        # Sweeps right to 183, then reaches 199, reverses to 37, 14
        self.assertEqual(res_r.service_order, [65, 67, 98, 122, 124, 183, 37, 14])
        # Total: (199 - 53) + (199 - 14) = 146 + 185 = 331
        self.assertEqual(res_r.total_movement, 331)

        # Left direction
        cfg_l = DiskConfig(
            min_cylinder=0,
            max_cylinder=199,
            initial_head=53,
            requests=[98, 183, 37, 122, 14, 124, 65, 67],
            direction=Direction.LEFT,
        )
        res_l = schedule_scan(cfg_l)
        # Sweeps left to 37, 14, hits 0, reverses to 65, 67, 98, 122, 124, 183
        self.assertEqual(res_l.service_order, [37, 14, 65, 67, 98, 122, 124, 183])
        # Total: (53 - 0) + (183 - 0) = 53 + 183 = 236
        self.assertEqual(res_l.total_movement, 236)

    # 6. SCAN Boundary Handling
    def test_06_scan_boundary_handling(self) -> None:
        res = schedule_scan(self.std_config)
        self.assertIn(199, res.full_path)
        boundary_moves = [m for m in res.movements if m.movement_type == MovementType.BOUNDARY]
        self.assertEqual(len(boundary_moves), 1)
        self.assertEqual(boundary_moves[0].to_cylinder, 199)
        self.assertFalse(boundary_moves[0].is_service)

    # 7. C-SCAN Wraparound
    def test_07_c_scan_wraparound(self) -> None:
        res = schedule_c_scan(self.std_config)
        # Right: 65, 67, 98, 122, 124, 183, reaches 199, wraps to 0, services 14, 37
        self.assertEqual(res.service_order, [65, 67, 98, 122, 124, 183, 14, 37])
        # Full path contains 199 and 0
        self.assertIn(199, res.full_path)
        self.assertIn(0, res.full_path)
        wrap_moves = [m for m in res.movements if m.movement_type == MovementType.WRAPAROUND]
        self.assertEqual(len(wrap_moves), 1)
        self.assertEqual(wrap_moves[0].from_cylinder, 199)
        self.assertEqual(wrap_moves[0].to_cylinder, 0)
        # Total: (199 - 53) + (199 - 0) + (37 - 0) = 146 + 199 + 37 = 382
        self.assertEqual(res.total_movement, 382)

    # 8. LOOK Turning Point (No boundary touch)
    def test_08_look_turning_point(self) -> None:
        res = schedule_look(self.std_config)
        # Sweeps right to max request 183, reverses without reaching 199
        self.assertEqual(res.service_order, [65, 67, 98, 122, 124, 183, 37, 14])
        self.assertNotIn(199, res.full_path)
        # Total: (183 - 53) + (183 - 14) = 130 + 169 = 299
        self.assertEqual(res.total_movement, 299)

    # 9. C-LOOK Circular Jump
    def test_09_c_look_circular_jump(self) -> None:
        res = schedule_c_look(self.std_config)
        # Sweeps right to 183, jumps directly to lowest request 14, then 37
        self.assertEqual(res.service_order, [65, 67, 98, 122, 124, 183, 14, 37])
        self.assertNotIn(199, res.full_path)
        self.assertNotIn(0, res.full_path)
        wrap_moves = [m for m in res.movements if m.movement_type == MovementType.WRAPAROUND]
        self.assertEqual(len(wrap_moves), 1)
        self.assertEqual(wrap_moves[0].from_cylinder, 183)
        self.assertEqual(wrap_moves[0].to_cylinder, 14)
        # Total: (183 - 53) + (183 - 14) + (37 - 14) = 130 + 169 + 23 = 322
        self.assertEqual(res.total_movement, 322)

    # 10. Empty Request Queue
    def test_10_empty_request_queue(self) -> None:
        config = DiskConfig(requests=[])
        for algo in ["FCFS", "SSTF", "SCAN", "C-SCAN", "LOOK", "C-LOOK"]:
            res = DiskScheduler.run(algo, config)
            self.assertEqual(res.total_movement, 0)
            self.assertEqual(res.requests_serviced, 0)
            self.assertEqual(res.average_movement, 0.0)
            self.assertEqual(res.service_order, [])
            self.assertEqual(res.full_path, [config.initial_head])

    # 11. Single Request
    def test_11_single_request(self) -> None:
        config = DiskConfig(initial_head=50, requests=[80])
        for algo in ["FCFS", "SSTF", "SCAN", "LOOK"]:
            res = DiskScheduler.run(algo, config)
            self.assertEqual(res.service_order, [80])
            self.assertEqual(res.total_movement, 30)
            self.assertEqual(res.requests_serviced, 1)

    # 12. Duplicate Requests
    def test_12_duplicate_requests(self) -> None:
        config = DiskConfig(initial_head=50, requests=[70, 70, 30])
        res = schedule_fcfs(config)
        self.assertEqual(res.service_order, [70, 70, 30])
        # 20 + 0 + 40 = 60
        self.assertEqual(res.total_movement, 60)

    # 13. Request at Initial Head Position
    def test_13_request_at_initial_head(self) -> None:
        config = DiskConfig(initial_head=50, requests=[50, 75])
        res = schedule_fcfs(config)
        self.assertEqual(res.service_order, [50, 75])
        self.assertEqual(res.total_movement, 25)

    # 14. Invalid Head Position
    def test_14_invalid_head_position(self) -> None:
        config = DiskConfig(min_cylinder=0, max_cylinder=100, initial_head=150)
        with self.assertRaises(DiskValidationError):
            validate_disk_config(config)

    # 15. Invalid Request Cylinders
    def test_15_invalid_request_cylinders(self) -> None:
        config = DiskConfig(min_cylinder=0, max_cylinder=100, initial_head=50, requests=[20, 120])
        with self.assertRaises(DiskValidationError):
            validate_disk_config(config)

    # 16. Invalid Disk Range (min >= max or negative min)
    def test_16_invalid_disk_range(self) -> None:
        with self.assertRaises(DiskValidationError):
            validate_disk_config(DiskConfig(min_cylinder=100, max_cylinder=50))
        with self.assertRaises(DiskValidationError):
            validate_disk_config(DiskConfig(min_cylinder=-10, max_cylinder=100))

    # 17. Invalid Direction
    def test_17_invalid_direction(self) -> None:
        with self.assertRaises(ValueError):
            Direction.from_str("diagonal")

    # 18. All Six Algorithms Return Valid Structured Results
    def test_18_all_algorithms_valid_results(self) -> None:
        for name in DiskScheduler.ALGORITHMS:
            res = DiskScheduler.run(name, self.std_config)
            self.assertIsInstance(res, DiskResult)
            self.assertEqual(res.algorithm_name, name)
            self.assertEqual(len(res.service_order), len(self.std_config.requests))
            self.assertGreater(len(res.movements), 0)

    # 19. Correct Total Movement Calculation from Segments
    def test_19_correct_total_movement_calculation(self) -> None:
        for name in DiskScheduler.ALGORITHMS:
            res = DiskScheduler.run(name, self.std_config)
            segment_sum = sum(m.distance for m in res.movements)
            self.assertEqual(res.total_movement, segment_sum)

    # 20. Correct Average Movement Calculation
    def test_20_correct_average_movement_calculation(self) -> None:
        res = schedule_fcfs(self.std_config)
        self.assertEqual(res.average_movement, 640 / 8)

    # 21. Algorithm Comparison Does Not Mutate Input
    def test_21_comparison_does_not_mutate_input(self) -> None:
        original_requests = list(self.std_config.requests)
        results = DiskScheduler.compare_all(self.std_config)
        self.assertEqual(self.std_config.requests, original_requests)
        self.assertEqual(len(results), 6)

    # 22. Comparison Results Match Individual Executions
    def test_22_comparison_results_match_individual(self) -> None:
        all_results = DiskScheduler.compare_all(self.std_config)
        single_fcfs = schedule_fcfs(self.std_config)
        single_sstf = schedule_sstf(self.std_config)
        self.assertEqual(all_results["FCFS"].total_movement, single_fcfs.total_movement)
        self.assertEqual(all_results["SSTF"].total_movement, single_sstf.total_movement)

    # 23. Request String Parser
    def test_23_parse_request_string(self) -> None:
        parsed = parse_request_string("10, 20  30; 40\n50", 0, 100)
        self.assertEqual(parsed, [10, 20, 30, 40, 50])
        with self.assertRaises(DiskValidationError):
            parse_request_string("10, invalid, 20", 0, 100)
        with self.assertRaises(DiskValidationError):
            parse_request_string("10, 150", 0, 100)


if __name__ == "__main__":
    unittest.main()
