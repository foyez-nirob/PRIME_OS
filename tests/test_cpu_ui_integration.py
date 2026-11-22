"""Integration tests for CPU Scheduling UI in PRIME OS."""

import unittest
from core.process.process_manager import ProcessManager
from core.scheduling.models import SchedulingAlgorithm
from ui.pages.cpu_page import CPUPage
from ui.main_window import MainWindow
from ui.qt_compat import QApplication


class TestCPUSchedulingUIIntegration(unittest.TestCase):
    """Integration test suite for CPUPage and MainWindow wiring."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance()
        if cls.app is None:
            cls.app = QApplication([])

    def setUp(self) -> None:
        self.process_manager = ProcessManager()
        self.page = CPUPage(process_manager=self.process_manager)

    def test_initial_ui_state_and_sample_workload(self) -> None:
        """Verify initial UI loads sample workload, executes default FCFS scheduling, and populates UI."""
        self.assertEqual(len(self.page._workload), 4)
        self.assertIsNotNone(self.page._last_result)
        self.assertEqual(self.page.results_table.rowCount(), 4)
        self.assertGreater(self.page.gantt_chart._total_time, 0)
        self.assertNotEqual(self.page.card_avg_wait.value_label.text(), "0.0 ms")

    def test_algorithm_switching(self) -> None:
        """Verify switching algorithms updates quantum visibility and scheduling result."""
        # 1. Switch to Round Robin
        self.page.algo_combo.setCurrentIndex(2)
        self.assertFalse(self.page.quantum_input.isHidden())
        self.assertFalse(self.page.quantum_label.isHidden())

        self.page.quantum_input.setValue(3)
        self.page.run_scheduling()
        self.assertEqual(self.page._last_result.algorithm, SchedulingAlgorithm.ROUND_ROBIN)
        self.assertEqual(self.page._last_result.time_quantum, 3)

        # 2. Switch to SJF
        self.page.algo_combo.setCurrentIndex(1)
        self.assertTrue(self.page.quantum_input.isHidden())
        self.page.run_scheduling()
        self.assertEqual(self.page._last_result.algorithm, SchedulingAlgorithm.SJF)

    def test_step_by_step_playback_controls(self) -> None:
        """Verify Next Step, Previous Step, and Reset update time labels and playhead."""
        self.page.reset_simulation()
        self.assertEqual(self.page.scheduler.timeline.current_tick, 0)
        self.assertIn("t = 0", self.page.time_display_label.text())

        # Next Step
        self.page.next_step()
        self.assertEqual(self.page.scheduler.timeline.current_tick, 1)
        self.assertIn("t = 1", self.page.time_display_label.text())

        # Previous Step
        self.page.previous_step()
        self.assertEqual(self.page.scheduler.timeline.current_tick, 0)
        self.assertIn("t = 0", self.page.time_display_label.text())

    def test_import_from_process_manager(self) -> None:
        """Verify importing processes from ProcessManager populates the scheduling workload."""
        self.process_manager.create_process("TaskA", arrival_time=0, priority=2, burst_time=5)
        self.process_manager.create_process("TaskB", arrival_time=1, priority=1, burst_time=3)

        self.page.import_from_process_manager()
        self.assertEqual(len(self.page._workload), 2)
        self.assertEqual([p.name for p in self.page._workload], ["TaskA", "TaskB"])
        self.assertEqual(self.page.results_table.rowCount(), 2)

    def test_clear_workload(self) -> None:
        """Verify clearing workload resets results table, metrics, and chart."""
        self.page.clear_workload()
        self.assertEqual(len(self.page._workload), 0)
        self.assertIsNone(self.page._last_result)
        self.assertEqual(self.page.results_table.rowCount(), 0)
        self.assertEqual(self.page.card_avg_wait.value_label.text(), "0.0 ms")

    def test_main_window_wires_cpu_page(self) -> None:
        """Verify MainWindow instantiates CPUPage and navigates to 'cpu' route."""
        window = MainWindow()
        self.assertIsInstance(window.cpu_page, CPUPage)
        self.assertIn("cpu", window._pages)
        self.assertIs(window._pages["cpu"], window.cpu_page)

        window.navigate_to_page("cpu")
        self.assertEqual(window.stacked_widget.currentWidget(), window.cpu_page)
        self.assertEqual(window.header.title_label.text(), "CPU Scheduling")


if __name__ == "__main__":
    unittest.main()
