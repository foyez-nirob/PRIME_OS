"""Unit tests for Contiguous Memory Management module in PRIME OS."""

import unittest
from core.memory.memory_block import MemoryBlock
from core.memory.allocation_strategy import AllocationStrategy
from core.memory.allocation import (
    AllocationRequest, InsufficientMemoryError, ExternalFragmentationError
)
from core.memory.memory_manager import MemoryManager


class TestContiguousMemoryManagement(unittest.TestCase):
    """Test suite covering all requirements of contiguous memory management."""

    def setUp(self) -> None:
        self.manager = MemoryManager(total_size=1000)

    # 1. Initial memory creation
    def test_01_initial_memory_creation(self) -> None:
        mgr = MemoryManager(total_size=1000)
        self.assertIsNotNone(mgr)
        blocks = mgr.blocks
        self.assertEqual(len(blocks), 1)
        self.assertFalse(blocks[0].is_allocated)
        self.assertEqual(blocks[0].start_address, 0)
        self.assertEqual(blocks[0].size, 1000)
        self.assertEqual(blocks[0].end_address, 1000)

    # 2. Correct total memory size
    def test_02_correct_total_memory_size(self) -> None:
        mgr = MemoryManager(total_size=2048)
        self.assertEqual(mgr.total_size, 2048)
        stats = mgr.get_statistics()
        self.assertEqual(stats.total_memory, 2048)
        self.assertEqual(stats.total_free, 2048)
        self.assertEqual(stats.total_allocated, 0)

    # 3. First-Fit allocation
    def test_03_first_fit_allocation(self) -> None:
        # Create holes: [0, 100) alloc, [100, 300) free (200), [300, 400) alloc, [400, 700) free (300), [700, 1000) alloc
        self.manager.allocate("A", 100)
        self.manager.allocate("H1", 200)
        self.manager.allocate("B", 100)
        self.manager.allocate("H2", 300)
        self.manager.allocate("C", 300)
        self.manager.deallocate("H1")
        self.manager.deallocate("H2")

        # Now free holes are 200 at addr 100, and 300 at addr 400.
        # First-fit for 150 should pick the first hole at addr 100!
        block = self.manager.allocate("Req_FF", 150, strategy=AllocationStrategy.FIRST_FIT)
        self.assertEqual(block.start_address, 100)
        self.assertEqual(block.size, 150)
        self.assertEqual(block.end_address, 250)

    # 4. Best-Fit allocation
    def test_04_best_fit_allocation(self) -> None:
        # Create free holes of sizes 400, 150, 300
        mgr = MemoryManager(1000)
        mgr.allocate("H1", 400)  # [0, 400)
        mgr.allocate("X1", 50)   # [400, 450)
        mgr.allocate("H2", 150)  # [450, 600)
        mgr.allocate("X2", 50)   # [600, 650)
        mgr.allocate("H3", 300)  # [650, 950)
        mgr.allocate("X3", 50)   # [950, 1000)

        mgr.deallocate("H1")
        mgr.deallocate("H2")
        mgr.deallocate("H3")

        # Free holes: 400 at 0, 150 at 450, 300 at 650
        # Best-Fit for 120 should pick the smallest block that fits: H2 (150 at 450)!
        allocated = mgr.allocate("Req_BF", 120, strategy=AllocationStrategy.BEST_FIT)
        self.assertEqual(allocated.start_address, 450)
        self.assertEqual(allocated.size, 120)

    # 5. Worst-Fit allocation
    def test_05_worst_fit_allocation(self) -> None:
        # Free holes of sizes 400 at 0, 150 at 450, 300 at 650
        mgr = MemoryManager(1000)
        mgr.allocate("H1", 400)
        mgr.allocate("X1", 50)
        mgr.allocate("H2", 150)
        mgr.allocate("X2", 50)
        mgr.allocate("H3", 300)
        mgr.allocate("X3", 50)

        mgr.deallocate("H1")
        mgr.deallocate("H2")
        mgr.deallocate("H3")

        # Worst-Fit for 120 should pick the largest available block: H1 (400 at 0)!
        allocated = mgr.allocate("Req_WF", 120, strategy=AllocationStrategy.WORST_FIT)
        self.assertEqual(allocated.start_address, 0)
        self.assertEqual(allocated.size, 120)

    # 6. Splitting a free block
    def test_06_splitting_free_block(self) -> None:
        mgr = MemoryManager(1000)
        block = mgr.allocate("P1", 250)
        self.assertEqual(block.start_address, 0)
        self.assertEqual(block.size, 250)

        blocks = mgr.blocks
        self.assertEqual(len(blocks), 2)
        self.assertTrue(blocks[0].is_allocated)
        self.assertEqual(blocks[0].size, 250)
        self.assertFalse(blocks[1].is_allocated)
        self.assertEqual(blocks[1].start_address, 250)
        self.assertEqual(blocks[1].size, 750)

    # 7. Exact-fit allocation
    def test_07_exact_fit_allocation(self) -> None:
        mgr = MemoryManager(300)
        block = mgr.allocate("P1", 300)
        self.assertEqual(block.start_address, 0)
        self.assertEqual(block.size, 300)

        blocks = mgr.blocks
        self.assertEqual(len(blocks), 1)
        self.assertTrue(blocks[0].is_allocated)
        self.assertEqual(blocks[0].allocation_id, "P1")

    # 8. Allocation failure when total free memory is insufficient
    def test_08_insufficient_total_memory(self) -> None:
        mgr = MemoryManager(500)
        mgr.allocate("P1", 400)
        with self.assertRaises(InsufficientMemoryError) as ctx:
            mgr.allocate("P2", 200)
        self.assertIn("Insufficient total memory", str(ctx.exception))

    # 9. Allocation failure caused by external fragmentation
    def test_09_external_fragmentation_failure(self) -> None:
        # Create holes of 100 and 150 -> total free = 250, but largest hole is 150
        mgr = MemoryManager(500)
        mgr.allocate("H1", 100)  # [0, 100)
        mgr.allocate("X1", 150)  # [100, 250)
        mgr.allocate("H2", 150)  # [250, 400)
        mgr.allocate("X2", 100)  # [400, 500)

        mgr.deallocate("H1")
        mgr.deallocate("H2")

        stats = mgr.get_statistics(pending_request_size=200)
        self.assertTrue(stats.external_fragmentation)
        self.assertEqual(stats.total_free, 250)
        self.assertEqual(stats.largest_free_block, 150)

        # Requesting 200 units must fail with ExternalFragmentationError!
        with self.assertRaises(ExternalFragmentationError) as ctx:
            mgr.allocate("P_FAIL", 200)
        self.assertIn("External fragmentation detected", str(ctx.exception))

    # 10. Deallocation
    def test_10_deallocation(self) -> None:
        mgr = MemoryManager(500)
        mgr.allocate("A", 100)
        released = mgr.deallocate("A")
        self.assertEqual(released.allocation_id, "A")
        self.assertEqual(released.size, 100)
        self.assertEqual(len(mgr.get_allocated_blocks()), 0)
        self.assertEqual(mgr.get_statistics().total_free, 500)

    # 11. Merging adjacent free blocks (Coalescing)
    def test_11_merging_adjacent_free_blocks(self) -> None:
        mgr = MemoryManager(1000)
        mgr.allocate("A", 100)  # [0, 100)
        mgr.allocate("B", 200)  # [100, 300)
        mgr.allocate("C", 150)  # [300, 450)
        # Free space is [450, 1000)

        # Deallocate C -> should coalesce with remaining free space [450, 1000) -> [300, 1000) (size 700)
        mgr.deallocate("C")
        free_blocks = mgr.get_free_blocks()
        self.assertEqual(len(free_blocks), 1)
        self.assertEqual(free_blocks[0].start_address, 300)
        self.assertEqual(free_blocks[0].size, 700)

        # Now deallocate B -> should coalesce with [300, 1000) -> [100, 1000) (size 900)
        mgr.deallocate("B")
        free_blocks = mgr.get_free_blocks()
        self.assertEqual(len(free_blocks), 1)
        self.assertEqual(free_blocks[0].start_address, 100)
        self.assertEqual(free_blocks[0].size, 900)

    # 12. Multiple consecutive deallocations
    def test_12_multiple_consecutive_deallocations(self) -> None:
        mgr = MemoryManager(1000)
        mgr.allocate("A", 200)
        mgr.allocate("B", 200)
        mgr.allocate("C", 200)
        mgr.allocate("D", 200)

        mgr.deallocate("A")
        mgr.deallocate("B")
        mgr.deallocate("C")
        mgr.deallocate("D")

        self.assertEqual(len(mgr.blocks), 1)
        self.assertFalse(mgr.blocks[0].is_allocated)
        self.assertEqual(mgr.blocks[0].size, 1000)

    # 13. Invalid allocation size
    def test_13_invalid_allocation_size(self) -> None:
        with self.assertRaises(ValueError):
            self.manager.allocate("P1", 0)
        with self.assertRaises(ValueError):
            self.manager.allocate("P2", -50)

    # 14. Invalid memory configuration
    def test_14_invalid_memory_configuration(self) -> None:
        with self.assertRaises(ValueError):
            MemoryManager(total_size=0)
        with self.assertRaises(ValueError):
            MemoryManager(total_size=-100)
        with self.assertRaises(ValueError):
            self.manager.reset(new_total_size=-500)

    # 15. Duplicate active allocation identifier
    def test_15_duplicate_active_allocation_id(self) -> None:
        self.manager.allocate("PROCA", 100)
        with self.assertRaises(ValueError) as ctx:
            self.manager.allocate("PROCA", 100)
        self.assertIn("already active", str(ctx.exception))

    # 16. Unknown allocation identifier deallocation
    def test_16_unknown_allocation_id(self) -> None:
        with self.assertRaises(KeyError) as ctx:
            self.manager.deallocate("NON_EXISTENT")
        self.assertIn("Unknown or inactive", str(ctx.exception))

    # 17. Correct memory utilization
    def test_17_memory_utilization(self) -> None:
        mgr = MemoryManager(1000)
        mgr.allocate("A", 250)
        mgr.allocate("B", 250)
        stats = mgr.get_statistics()
        self.assertEqual(stats.total_allocated, 500)
        self.assertAlmostEqual(stats.memory_utilization, 50.0)
        self.assertAlmostEqual(stats.free_memory_percentage, 50.0)

    # 18. Correct total free memory
    def test_18_total_free_memory(self) -> None:
        mgr = MemoryManager(1000)
        mgr.allocate("A", 150)
        mgr.allocate("B", 350)
        stats = mgr.get_statistics()
        self.assertEqual(stats.total_free, 500)

    # 19. Correct largest free block
    def test_19_largest_free_block(self) -> None:
        mgr = MemoryManager(1000)
        mgr.allocate("A", 100)
        mgr.allocate("X1", 100)
        mgr.allocate("B", 300)
        mgr.allocate("X2", 100)
        mgr.deallocate("A")
        mgr.deallocate("B")
        # Free blocks are 100 at 0, 300 at 200, and 400 at 600
        stats = mgr.get_statistics()
        self.assertEqual(stats.largest_free_block, 400)

    # 20. Correct external fragmentation analysis
    def test_20_external_fragmentation_analysis(self) -> None:
        mgr = MemoryManager(1000)
        mgr.allocate("A", 100)
        # 1 free block of 900 -> no external fragmentation
        self.assertFalse(mgr.get_statistics().external_fragmentation)

        mgr.allocate("B", 200)
        mgr.allocate("C", 100)
        mgr.deallocate("B")
        # Free blocks: 200 at 100, and 600 at 400 -> total free = 800, largest = 600
        # A request of 700 will trigger external fragmentation
        stats = mgr.get_statistics(pending_request_size=700)
        self.assertTrue(stats.external_fragmentation)

    # 21. Consistency of memory map after multiple operations
    def test_21_memory_map_consistency(self) -> None:
        mgr = MemoryManager(1000)
        mgr.allocate("A", 100)
        mgr.allocate("B", 200)
        mgr.allocate("C", 300)
        mgr.deallocate("B")
        mgr.allocate("D", 150, strategy=AllocationStrategy.FIRST_FIT)
        mgr.deallocate("A")
        mgr.deallocate("C")
        mgr.deallocate("D")

        # After all deallocations, memory should be 1 contiguous block of size 1000 starting at 0
        blocks = mgr.blocks
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0].start_address, 0)
        self.assertEqual(blocks[0].size, 1000)
        self.assertFalse(blocks[0].is_allocated)

    # 22. Strategy comparison does not mutate active simulation state
    def test_22_strategy_comparison_does_not_mutate_state(self) -> None:
        mgr = MemoryManager(1000)
        mgr.allocate("INIT_A", 200)
        initial_blocks = [b.to_dict() for b in mgr.blocks]

        requests = [
            AllocationRequest(allocation_id="R1", size=150),
            AllocationRequest(allocation_id="R2", size=300),
            AllocationRequest(allocation_id="R3", size=500),
        ]
        results = mgr.compare_strategies(requests)
        self.assertIn(AllocationStrategy.FIRST_FIT, results)
        self.assertIn(AllocationStrategy.BEST_FIT, results)
        self.assertIn(AllocationStrategy.WORST_FIT, results)

        # Verify active mgr was NOT mutated
        current_blocks = [b.to_dict() for b in mgr.blocks]
        self.assertEqual(initial_blocks, current_blocks)

    # Demonstration Test Case from SRS 7.1
    def test_demonstration_case_srs_7_1(self) -> None:
        """Verify the exact scenario documented in SRS Part 7.1."""
        mgr = MemoryManager(1000)
        mgr.allocate("A", 100)
        mgr.allocate("B", 200)
        mgr.allocate("C", 150)

        # Deallocate B
        mgr.deallocate("B")

        # Total free memory: 1000 - (100 + 150) = 750 units (holes: 200 and 550)
        stats = mgr.get_statistics()
        self.assertEqual(stats.total_free, 750)
        self.assertEqual(stats.total_allocated, 250)
        self.assertEqual(stats.free_block_count, 2)
        self.assertEqual(stats.largest_free_block, 550)

        # External fragmentation test:
        # Create state with free blocks of 100, 200, 150 -> total 450
        mgr_frag = MemoryManager(450)
        mgr_frag.allocate("T1", 100)
        mgr_frag.allocate("G1", 1)
        mgr_frag.allocate("T2", 200)
        mgr_frag.allocate("G2", 1)
        mgr_frag.deallocate("T1")
        mgr_frag.deallocate("T2")

        # Free blocks are 100, 200, and 148 -> total free = 448
        # Request: 300 units
        frag_stats = mgr_frag.get_statistics(pending_request_size=300)
        self.assertTrue(frag_stats.external_fragmentation)

        with self.assertRaises(ExternalFragmentationError):
            mgr_frag.allocate("REQ_300", 300)


if __name__ == "__main__":
    unittest.main()
