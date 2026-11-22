"""UI Integration tests for Contiguous Memory and Virtual Memory modules."""

import unittest
from ui.qt_compat import QApplication
from ui.main_window import MainWindow
from ui.pages.memory_page import MemoryPage
from ui.pages.virtual_memory_page import VirtualMemoryPage
from core.memory.allocation_strategy import AllocationStrategy


class TestMemoryAndVirtualMemoryUIIntegration(unittest.TestCase):
    """Integration test suite verifying UI workflows and page routing."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance()
        if cls.app is None:
            cls.app = QApplication([])

    def test_01_main_window_wires_memory_and_vm_pages(self) -> None:
        """Verify MainWindow instantiates MemoryPage and VirtualMemoryPage."""
        window = MainWindow()
        self.assertIn("memory", window._pages)
        self.assertIn("virtual_memory", window._pages)
        self.assertIsInstance(window._pages["memory"], MemoryPage)
        self.assertIsInstance(window._pages["virtual_memory"], VirtualMemoryPage)

        # Navigate to memory
        window.navigate_to_page("memory")
        self.assertEqual(window.stacked_widget.currentWidget(), window.memory_page)
        self.assertEqual(window.header.title_label.text(), "Memory Management")

        # Navigate to virtual memory
        window.navigate_to_page("virtual_memory")
        self.assertEqual(window.stacked_widget.currentWidget(), window.virtual_memory_page)
        self.assertEqual(window.header.title_label.text(), "Virtual Memory")

    def test_02_memory_page_workflow(self) -> None:
        """Verify allocation, deallocation, and demonstration workflow in MemoryPage."""
        page = MemoryPage()

        # Initial state
        self.assertEqual(page.card_total.value_label.text(), "1000 u")
        self.assertEqual(page.alloc_table.rowCount(), 0)

        # Allocate
        page.id_input.setText("M1")
        page.name_input.setText("Proc-M1")
        page.size_spin.setValue(120)
        page._on_allocate_clicked()

        self.assertEqual(page.alloc_table.rowCount(), 1)
        self.assertEqual(page.card_allocated.value_label.text(), "120 u")

        # Free allocation
        page._deallocate_by_id("M1")
        self.assertEqual(page.alloc_table.rowCount(), 0)
        self.assertEqual(page.card_allocated.value_label.text(), "0 u")

        # Load demonstration
        page._on_load_demonstration()
        self.assertEqual(page.alloc_table.rowCount(), 2)  # A and C active (B was freed)
        self.assertEqual(page.card_allocated.value_label.text(), "250 u")

    def test_03_virtual_memory_page_workflow(self) -> None:
        """Verify simulation run, playback stepping, and metrics in VirtualMemoryPage."""
        page = VirtualMemoryPage()

        # Load default demonstration
        page._load_default_workload()
        self.assertEqual(page.card_refs.value_label.text(), "13")
        self.assertEqual(page.card_faults.value_label.text(), "10")  # FIFO default
        self.assertEqual(page.card_hits.value_label.text(), "3")

        # Switch to LRU and run
        page.algo_combo.setCurrentText("LRU")
        page._on_run_simulation()
        self.assertEqual(page.card_faults.value_label.text(), "9")  # LRU faults
        self.assertEqual(page.card_hits.value_label.text(), "4")

        # Step forward and backward
        page._step_forward()
        self.assertEqual(page._current_step_index, 1)
        page._step_backward()
        self.assertEqual(page._current_step_index, 0)

        # Reset playback
        page._on_playback_reset()
        self.assertEqual(page._current_step_index, -1)


if __name__ == "__main__":
    unittest.main()
