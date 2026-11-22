"""Integration tests for Process Management UI in PRIME OS."""

import unittest
from core.process.process_state import ProcessState
from core.process.process_manager import ProcessManager
from ui.pages.process_page import ProcessPage
from ui.main_window import MainWindow
from ui.qt_compat import QApplication


class TestProcessUIIntegration(unittest.TestCase):
    """Integration test suite for ProcessPage and MainWindow wiring."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance()
        if cls.app is None:
            cls.app = QApplication([])

    def setUp(self) -> None:
        self.manager = ProcessManager()
        self.page = ProcessPage(process_manager=self.manager)

    def test_initial_ui_state(self) -> None:
        """Verify initial UI state with 0 processes."""
        self.assertEqual(self.page.card_total.value_label.text(), "0")
        self.assertEqual(self.page.card_new.value_label.text(), "0")
        self.assertEqual(self.page.card_ready.value_label.text(), "0")
        self.assertEqual(self.page.card_running.value_label.text(), "0")
        self.assertEqual(self.page.card_terminated.value_label.text(), "0")
        self.assertFalse(self.page.empty_label.isHidden())
        self.assertTrue(self.page.table.isHidden())

    def test_process_creation_and_refresh(self) -> None:
        """Verify that creating processes updates summary cards and table rows."""
        p1 = self.manager.create_process("Init-Task", arrival_time=0, priority=1)
        p2 = self.manager.create_process("Worker-Task", arrival_time=2, priority=3)

        self.page.refresh()

        self.assertEqual(self.page.card_total.value_label.text(), "2")
        self.assertEqual(self.page.card_new.value_label.text(), "2")
        self.assertTrue(self.page.empty_label.isHidden())
        self.assertFalse(self.page.table.isHidden())
        self.assertEqual(self.page.table.rowCount(), 2)

        # Verify row 0 PID and Name
        self.assertEqual(self.page.table.item(0, 0).text(), f"P{p1.pid}")
        self.assertEqual(self.page.table.item(0, 1).text(), "Init-Task")

    def test_state_transitions_reflected_in_ui(self) -> None:
        """Verify that state transitions update summary counts and action widgets."""
        p1 = self.manager.create_process("WebBrowser")
        self.page.refresh()
        self.assertEqual(self.page.card_new.value_label.text(), "1")

        # Move to Ready
        self.manager.transition_process(p1.pid, ProcessState.READY)
        self.page.refresh()
        self.assertEqual(self.page.card_new.value_label.text(), "0")
        self.assertEqual(self.page.card_ready.value_label.text(), "1")

        # Dispatch to Running
        self.manager.transition_process(p1.pid, ProcessState.RUNNING)
        self.page.refresh()
        self.assertEqual(self.page.card_ready.value_label.text(), "0")
        self.assertEqual(self.page.card_running.value_label.text(), "1")

        # Terminate
        self.manager.terminate_process(p1.pid)
        self.page.refresh()
        self.assertEqual(self.page.card_running.value_label.text(), "0")
        self.assertEqual(self.page.card_terminated.value_label.text(), "1")

    def test_pcb_panel_updates_on_selection(self) -> None:
        """Verify that PCB inspector updates with process metadata when selected."""
        p1 = self.manager.create_process("DatabaseDaemon", arrival_time=5, priority=4, memory_limit_kb=256)
        self.page.refresh()

        self.page._selected_pid = p1.pid
        self.page._update_pcb_panel(p1)

        self.assertIn(f"PID: {p1.pid}", self.page.pcb_title.text())
        self.assertIn("DatabaseDaemon", self.page.pcb_title.text())

    def test_main_window_wires_process_page(self) -> None:
        """Verify MainWindow instantiates ProcessPage and navigates to it."""
        window = MainWindow()
        self.assertIsInstance(window.process_page, ProcessPage)
        self.assertIn("process", window._pages)
        self.assertIs(window._pages["process"], window.process_page)

        # Navigate to process
        window.navigate_to_page("process")
        self.assertEqual(window.stacked_widget.currentWidget(), window.process_page)
        self.assertEqual(window.header.title_label.text(), "Process Management")


if __name__ == "__main__":
    unittest.main()
