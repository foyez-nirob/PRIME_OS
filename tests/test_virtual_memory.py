"""Unit tests for Virtual Memory and Page Replacement algorithms in PRIME OS."""

import unittest
from core.page_replacement.models import (
    PageReplacementAlgorithm, PageAccessStep, PageReplacementResult
)
from core.page_replacement.fifo import run_fifo
from core.page_replacement.lru import run_lru
from core.page_replacement.page_replacement_manager import PageReplacementManager


class TestVirtualMemoryPageReplacement(unittest.TestCase):
    """Test suite covering all requirements of Virtual Memory and Page Replacement."""

    # 1. Initial empty frames
    def test_01_initial_empty_frames(self) -> None:
        result = run_fifo([], 3)
        self.assertEqual(result.frame_count, 3)
        self.assertEqual(len(result.steps), 0)
        self.assertEqual(result.total_references, 0)
        self.assertEqual(result.total_faults, 0)
        self.assertEqual(result.total_hits, 0)

    # 2. FIFO with available frames
    def test_02_fifo_with_available_frames(self) -> None:
        seq = [1, 2, 3]
        res = run_fifo(seq, 3)
        self.assertEqual(res.total_faults, 3)
        self.assertEqual(res.total_hits, 0)
        self.assertEqual(res.total_replacements, 0)
        self.assertEqual(res.steps[0].frames_after, [1, None, None])
        self.assertEqual(res.steps[1].frames_after, [1, 2, None])
        self.assertEqual(res.steps[2].frames_after, [1, 2, 3])

    # 3. FIFO replacement when all frames are occupied
    def test_03_fifo_replacement_when_occupied(self) -> None:
        seq = [1, 2, 3, 4]
        res = run_fifo(seq, 3)
        self.assertEqual(res.total_faults, 4)
        self.assertEqual(res.total_replacements, 1)
        # Page 1 was oldest, so it was replaced by 4
        self.assertEqual(res.steps[3].victim_page, 1)
        self.assertEqual(res.steps[3].frames_after, [4, 2, 3])

    # 4. FIFO page hit does not change insertion order
    def test_04_fifo_hit_does_not_change_order(self) -> None:
        # Load 1, 2, 3. Hit on 1. Then reference 4.
        # Under FIFO, 1 entered first, so referencing 1 again must NOT make it newer!
        # When 4 enters, 1 must STILL be the victim!
        seq = [1, 2, 3, 1, 4]
        res = run_fifo(seq, 3)
        self.assertEqual(res.total_hits, 1)
        self.assertTrue(res.steps[3].is_hit)  # Hit on page 1
        self.assertFalse(res.steps[4].is_hit)  # Fault on page 4
        self.assertEqual(res.steps[4].victim_page, 1)  # Victim MUST be page 1

    # 5. LRU with available frames
    def test_05_lru_with_available_frames(self) -> None:
        seq = [1, 2, 3]
        res = run_lru(seq, 3)
        self.assertEqual(res.total_faults, 3)
        self.assertEqual(res.total_hits, 0)
        self.assertEqual(res.total_replacements, 0)
        self.assertEqual(res.steps[2].frames_after, [1, 2, 3])

    # 6. LRU replacement
    def test_06_lru_replacement(self) -> None:
        seq = [1, 2, 3, 4]
        res = run_lru(seq, 3)
        self.assertEqual(res.total_faults, 4)
        self.assertEqual(res.total_replacements, 1)
        self.assertEqual(res.steps[3].victim_page, 1)
        self.assertEqual(res.steps[3].frames_after, [4, 2, 3])

    # 7. LRU page hit updates recent-use order
    def test_07_lru_hit_updates_recent_order(self) -> None:
        # Load 1, 2, 3. Hit on 1!
        # Now recent order is: 2 (oldest), 3, 1 (newest).
        # When 4 enters, 2 MUST be the victim, NOT 1!
        seq = [1, 2, 3, 1, 4]
        res = run_lru(seq, 3)
        self.assertEqual(res.total_hits, 1)
        self.assertTrue(res.steps[3].is_hit)
        self.assertFalse(res.steps[4].is_hit)
        self.assertEqual(res.steps[4].victim_page, 2)  # In LRU, page 2 is evicted!
        self.assertEqual(res.steps[4].frames_after, [1, 4, 3])

    # 8. Single frame
    def test_08_single_frame(self) -> None:
        seq = [1, 2, 1, 3]
        res_fifo = run_fifo(seq, 1)
        res_lru = run_lru(seq, 1)
        self.assertEqual(res_fifo.total_faults, 4)
        self.assertEqual(res_lru.total_faults, 4)
        self.assertEqual(res_fifo.total_replacements, 3)
        self.assertEqual(res_lru.total_replacements, 3)

    # 9. Multiple frames
    def test_09_multiple_frames(self) -> None:
        seq = [1, 2, 3, 4, 5, 6]
        res = run_fifo(seq, 6)
        self.assertEqual(res.total_faults, 6)
        self.assertEqual(res.total_hits, 0)
        self.assertEqual(res.total_replacements, 0)
        self.assertEqual(res.steps[-1].frames_after, [1, 2, 3, 4, 5, 6])

    # 10. Repeated page references
    def test_10_repeated_page_references(self) -> None:
        seq = [1, 1, 1, 1, 1]
        res_fifo = run_fifo(seq, 3)
        res_lru = run_lru(seq, 3)
        self.assertEqual(res_fifo.total_faults, 1)
        self.assertEqual(res_fifo.total_hits, 4)
        self.assertEqual(res_lru.total_faults, 1)
        self.assertEqual(res_lru.total_hits, 4)

    # 11. Empty reference sequence
    def test_11_empty_reference_sequence(self) -> None:
        res = run_fifo([], 4)
        self.assertEqual(res.total_references, 0)
        self.assertEqual(res.hit_ratio, 0.0)
        self.assertEqual(res.fault_ratio, 0.0)
        self.assertEqual(len(res.steps), 0)

    # 12. Invalid frame count
    def test_12_invalid_frame_count(self) -> None:
        with self.assertRaises(ValueError):
            run_fifo([1, 2], 0)
        with self.assertRaises(ValueError):
            run_lru([1, 2], -2)

    # 13. Invalid page references
    def test_13_invalid_page_references(self) -> None:
        with self.assertRaises(ValueError):
            run_fifo([1, -2, 3], 3)
        with self.assertRaises(ValueError):
            run_lru([1, "invalid", 3], 3)  # type: ignore

    # 14. Correct hit count
    def test_14_correct_hit_count(self) -> None:
        seq = [1, 2, 3, 2, 1]
        res = run_fifo(seq, 3)
        self.assertEqual(res.total_hits, 2)

    # 15. Correct fault count
    def test_15_correct_fault_count(self) -> None:
        seq = [1, 2, 3, 2, 1]
        res = run_fifo(seq, 3)
        self.assertEqual(res.total_faults, 3)

    # 16. Correct replacement count
    def test_16_correct_replacement_count(self) -> None:
        seq = [1, 2, 3, 4, 5]
        res = run_fifo(seq, 3)
        # Frames fill with 1, 2, 3 (3 faults, 0 replacements)
        # 4 evicts 1 (replacement 1)
        # 5 evicts 2 (replacement 2)
        self.assertEqual(res.total_replacements, 2)

    # 17. Correct hit ratio
    def test_17_correct_hit_ratio(self) -> None:
        seq = [1, 2, 1, 2]
        res = run_fifo(seq, 2)
        # 2 faults, 2 hits -> 50.0%
        self.assertAlmostEqual(res.hit_ratio, 50.0)

    # 18. Correct fault ratio
    def test_18_correct_fault_ratio(self) -> None:
        seq = [1, 2, 3, 4]
        res = run_fifo(seq, 2)
        # 4 faults, 0 hits -> 100.0%
        self.assertAlmostEqual(res.fault_ratio, 100.0)

    # 19. FIFO/LRU comparison with identical input
    def test_19_fifo_lru_comparison(self) -> None:
        seq = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2]
        results = PageReplacementManager.compare_algorithms(seq, 3)
        self.assertIn(PageReplacementAlgorithm.FIFO, results)
        self.assertIn(PageReplacementAlgorithm.LRU, results)
        self.assertEqual(results[PageReplacementAlgorithm.FIFO].total_references, 13)
        self.assertEqual(results[PageReplacementAlgorithm.LRU].total_references, 13)

    # 20. Result history consistency
    def test_20_result_history_consistency(self) -> None:
        seq = [2, 3, 2, 1, 5, 2, 4]
        res = run_lru(seq, 3)
        self.assertEqual(len(res.steps), len(seq))
        for idx, step in enumerate(res.steps):
            self.assertEqual(step.step_number, idx + 1)
            self.assertEqual(step.page, seq[idx])
            self.assertEqual(len(step.frames_after), 3)

    # Demonstration Test Case from SRS 7.2
    def test_demonstration_case_srs_7_2(self) -> None:
        """Verify the exact scenario documented in SRS Part 7.2.
        
        Reference sequence: 7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2
        Number of frames: 3
        Expected:
        - FIFO: 10 page faults, 3 page hits
        - LRU: 9 page faults, 4 page hits
        """
        seq = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2]
        fifo_res = PageReplacementManager.run_simulation(PageReplacementAlgorithm.FIFO, seq, 3)
        lru_res = PageReplacementManager.run_simulation(PageReplacementAlgorithm.LRU, seq, 3)

        self.assertEqual(fifo_res.total_faults, 10, "FIFO must produce exactly 10 page faults")
        self.assertEqual(fifo_res.total_hits, 3, "FIFO must produce exactly 3 page hits")
        self.assertEqual(fifo_res.total_references, 13)

        self.assertEqual(lru_res.total_faults, 9, "LRU must produce exactly 9 page faults")
        self.assertEqual(lru_res.total_hits, 4, "LRU must produce exactly 4 page hits")
        self.assertEqual(lru_res.total_references, 13)

    def test_reference_string_parser(self) -> None:
        """Test input string parsing with various delimiters."""
        p1 = PageReplacementManager.parse_reference_sequence("7, 0, 1, 2, 0, 3")
        self.assertEqual(p1, [7, 0, 1, 2, 0, 3])

        p2 = PageReplacementManager.parse_reference_sequence("7 0 1 2 0 3")
        self.assertEqual(p2, [7, 0, 1, 2, 0, 3])

        p3 = PageReplacementManager.parse_reference_sequence("7;0;1;2;0;3")
        self.assertEqual(p3, [7, 0, 1, 2, 0, 3])

        p4 = PageReplacementManager.parse_reference_sequence("")
        self.assertEqual(p4, [])

        with self.assertRaises(ValueError):
            PageReplacementManager.parse_reference_sequence("1, -2, 3")
        with self.assertRaises(ValueError):
            PageReplacementManager.parse_reference_sequence("1, abc, 3")


if __name__ == "__main__":
    unittest.main()
