"""UI Integration tests for Disk Scheduling and Protection/Security pages in PRIME OS."""

import os
import unittest
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from ui.qt_compat import QApplication
from ui.main_window import MainWindow
from ui.pages.disk_page import DiskPage
from ui.pages.security_page import SecurityPage
from ui.pages.module_placeholder_page import ModulePlaceholderPage
from core.disk.models import Direction
from core.security.models import Permission


class TestDiskAndSecurityUIIntegration(unittest.TestCase):
    """Integration test suite ensuring Disk and Security pages are correctly routed and functional."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance()
        if cls.app is None:
            cls.app = QApplication([])

    def setUp(self) -> None:
        self.window = MainWindow()

    def tearDown(self) -> None:
        self.window.close()

    # ------------------------------------------------------------------
    # Routing & Registration Tests
    # ------------------------------------------------------------------

    def test_01_disk_page_registered_and_not_placeholder(self) -> None:
        """Verify Disk Scheduling page is an instance of DiskPage, not placeholder."""
        page = self.window._pages.get("disk")
        self.assertIsNotNone(page)
        self.assertIsInstance(page, DiskPage)
        self.assertNotIsInstance(page, ModulePlaceholderPage)

    def test_02_security_page_registered_and_not_placeholder(self) -> None:
        """Verify Protection & Security page is an instance of SecurityPage, not placeholder."""
        page = self.window._pages.get("security")
        self.assertIsNotNone(page)
        self.assertIsInstance(page, SecurityPage)
        self.assertNotIsInstance(page, ModulePlaceholderPage)

    def test_03_navigation_to_disk_and_security(self) -> None:
        """Verify navigate_to_page switches stacked widget to Disk and Security pages."""
        self.window.navigate_to_page("disk")
        self.assertIs(self.window.stacked_widget.currentWidget(), self.window.disk_page)

        self.window.navigate_to_page("security")
        self.assertIs(self.window.stacked_widget.currentWidget(), self.window.security_page)

    def test_04_only_shell_remains_as_placeholder(self) -> None:
        """Verify all registered modules are functional pages, not placeholders."""
        functional_pages = {
            "dashboard", "process", "cpu", "memory", "virtual_memory",
            "deadlock", "file_system", "disk", "security", "shell"
        }
        for page_id in functional_pages:
            self.assertNotIsInstance(
                self.window._pages[page_id],
                ModulePlaceholderPage,
                f"Page '{page_id}' should be a functional module."
            )

    # ------------------------------------------------------------------
    # Disk Scheduling UI Tests
    # ------------------------------------------------------------------

    def test_05_disk_initial_state_and_fcfs(self) -> None:
        """Verify Disk page loads standard example and computes FCFS metrics."""
        page: DiskPage = self.window.disk_page
        self.assertEqual(page._active_algorithm, "FCFS")
        self.assertEqual(page._current_config.initial_head, 53)
        self.assertEqual(page._current_result.total_movement, 640)
        self.assertEqual(page.card_total_mov.value_label.text(), "640 Cylinders")
        self.assertEqual(page.table_movements.rowCount(), 8)
        self.assertIsNotNone(page.trajectory_widget._result)

    def test_06_disk_algorithm_switching(self) -> None:
        """Verify switching algorithm re-computes results, trajectory, and movements."""
        page: DiskPage = self.window.disk_page

        # Switch to SSTF
        page._on_select_algorithm("SSTF")
        self.assertEqual(page._current_result.total_movement, 236)
        self.assertEqual(page.card_total_mov.value_label.text(), "236 Cylinders")

        # Switch to SCAN
        page._on_select_algorithm("SCAN")
        self.assertEqual(page._current_result.total_movement, 331)

        # Switch to C-SCAN
        page._on_select_algorithm("C-SCAN")
        self.assertEqual(page._current_result.total_movement, 382)

        # Switch to LOOK
        page._on_select_algorithm("LOOK")
        self.assertEqual(page._current_result.total_movement, 299)

        # Switch to C-LOOK
        page._on_select_algorithm("C-LOOK")
        self.assertEqual(page._current_result.total_movement, 322)

    def test_07_disk_playback_step_forward_and_reset(self) -> None:
        """Verify step-forward and reset simulation controls update trajectory step limit."""
        page: DiskPage = self.window.disk_page
        page._on_select_algorithm("FCFS")

        # Reset playback to step 0
        page._on_step_reset()
        self.assertEqual(page._current_step_index, 0)
        self.assertEqual(page.table_movements.rowCount(), 0)

        # Step forward
        page._on_step_forward()
        self.assertEqual(page._current_step_index, 1)
        self.assertEqual(page.table_movements.rowCount(), 1)

        # Run all
        page._on_run_all_steps()
        self.assertEqual(page._current_step_index, 8)
        self.assertEqual(page.table_movements.rowCount(), 8)

    def test_08_disk_comparison_table_populates_all_six(self) -> None:
        """Verify multi-algorithm comparison evaluates all six algorithms."""
        page: DiskPage = self.window.disk_page
        page._run_all_algorithms_comparison()
        self.assertEqual(page.table_comparison.rowCount(), 6)

        # Check SSTF has the LOWEST MOVEMENT badge for the standard example
        found_winner = False
        for r in range(6):
            badge_item = page.table_comparison.item(r, 4)
            if badge_item and "LOWEST" in badge_item.text():
                algo_item = page.table_comparison.item(r, 0)
                self.assertEqual(algo_item.text(), "SSTF")
                found_winner = True
        self.assertTrue(found_winner, "Comparison table should identify SSTF as lowest movement winner.")

    # ------------------------------------------------------------------
    # Protection & Security UI Tests
    # ------------------------------------------------------------------

    def test_09_security_initial_state_seeded(self) -> None:
        """Verify Security page loads default users, groups, and resources."""
        page: SecurityPage = self.window.security_page
        self.assertGreaterEqual(page.table_users.rowCount(), 3)
        self.assertGreaterEqual(page.table_groups.rowCount(), 3)
        self.assertGreaterEqual(page.table_resources.rowCount(), 4)
        self.assertIn("student1", page.label_session_info.text())

    def test_10_security_access_tester_granted_and_denied(self) -> None:
        """Verify access tester produces accurate ACCESS GRANTED and ACCESS DENIED results."""
        page: SecurityPage = self.window.security_page

        # 1. student1 accessing /home/student1/project.c with READ (Owner has rwx)
        page.combo_test_user.setCurrentText("student1")
        page.combo_test_resource.setCurrentText("/home/student1/project.c")
        page.combo_test_op.setCurrentIndex(0)  # Read
        page._on_check_access()
        self.assertIn("ACCESS GRANTED", page.label_access_result.text())
        self.assertIn("OWNER", page.label_access_result.text())

        # 2. guest accessing /etc/shadow with READ (Others has 000)
        page.combo_test_user.setCurrentText("guest")
        page.combo_test_resource.setCurrentText("/etc/shadow")
        page.combo_test_op.setCurrentIndex(0)  # Read
        page._on_check_access()
        self.assertIn("ACCESS DENIED", page.label_access_result.text())

        # 3. root accessing /etc/shadow with READ (Admin override)
        page.combo_test_user.setCurrentText("root")
        page.combo_test_resource.setCurrentText("/etc/shadow")
        page.combo_test_op.setCurrentIndex(0)  # Read
        page._on_check_access()
        self.assertIn("ACCESS GRANTED", page.label_access_result.text())
        self.assertIn("ADMIN", page.label_access_result.text())

    def test_11_security_permission_editor(self) -> None:
        """Verify interactive permission editor updates resource permissions."""
        page: SecurityPage = self.window.security_page
        res_name = "shared_doc.txt"
        page.combo_perm_res.setCurrentText(res_name)

        # Uncheck others write and read
        page.chk_u_r.setChecked(False)
        page.chk_u_w.setChecked(False)
        page.chk_u_x.setChecked(False)

        # Apply permissions
        page._on_save_permissions()

        # Check resource in SecurityManager
        updated_res = page.sm.get_resource(res_name)
        self.assertFalse(updated_res.permissions.others_read)
        self.assertEqual(updated_res.permissions.to_numeric()[-1], "0")

    def test_12_security_user_switching_and_audit_log(self) -> None:
        """Verify switching simulated user updates session banner and audit log."""
        page: SecurityPage = self.window.security_page
        page.combo_switch_user.setCurrentText("root")
        page._on_switch_user()

        self.assertEqual(page.sm.current_username, "root")
        self.assertIn("root", page.label_session_info.text())
        self.assertGreater(page.table_audit.rowCount(), 0)


if __name__ == "__main__":
    unittest.main()
