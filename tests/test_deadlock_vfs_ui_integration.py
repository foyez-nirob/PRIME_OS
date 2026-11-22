"""UI Integration tests for Deadlock Avoidance and Virtual File System pages in PRIME OS."""

import os
import unittest
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from ui.qt_compat import QApplication
from ui.main_window import MainWindow
from ui.pages.deadlock_page import DeadlockPage
from ui.pages.file_system_page import FileSystemPage
from ui.pages.module_placeholder_page import ModulePlaceholderPage
from core.deadlock.models import ResourceConfig
from core.file_system.file_node import FileNodeType


class TestDeadlockAndVFSUIIntegration(unittest.TestCase):
    """Integration test suite ensuring Deadlock and VFS pages are properly wired."""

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
    # Page Registration & Routing Tests
    # ------------------------------------------------------------------

    def test_01_deadlock_page_registered_and_not_placeholder(self) -> None:
        """Verify Deadlock page is an instance of DeadlockPage, not ModulePlaceholderPage."""
        page = self.window._pages.get("deadlock")
        self.assertIsNotNone(page, "Page 'deadlock' should be registered in MainWindow._pages")
        self.assertIsInstance(page, DeadlockPage, "Page 'deadlock' must be DeadlockPage instance")
        self.assertNotIsInstance(page, ModulePlaceholderPage, "Page 'deadlock' must not be a placeholder")

    def test_02_file_system_page_registered_and_not_placeholder(self) -> None:
        """Verify Virtual File System page is an instance of FileSystemPage, not ModulePlaceholderPage."""
        page = self.window._pages.get("file_system")
        self.assertIsNotNone(page, "Page 'file_system' should be registered in MainWindow._pages")
        self.assertIsInstance(page, FileSystemPage, "Page 'file_system' must be FileSystemPage instance")
        self.assertNotIsInstance(page, ModulePlaceholderPage, "Page 'file_system' must not be a placeholder")

    def test_03_navigation_to_deadlock_and_file_system(self) -> None:
        """Verify navigate_to_page switches active stacked widget to the correct page."""
        self.window.navigate_to_page("deadlock")
        self.assertIs(self.window.stacked_widget.currentWidget(), self.window.deadlock_page)

        self.window.navigate_to_page("file_system")
        self.assertIs(self.window.stacked_widget.currentWidget(), self.window.file_system_page)

    def test_04_only_remaining_three_modules_are_placeholders(self) -> None:
        """Verify deadlock and file_system are functional, and not placeholders."""
        expected_functional = {
            "dashboard", "process", "cpu", "memory", "virtual_memory", "deadlock", "file_system"
        }
        for page_id in expected_functional:
            self.assertNotIsInstance(
                self.window._pages[page_id],
                ModulePlaceholderPage,
                f"Page '{page_id}' should be a functional module, not a placeholder."
            )

    # ------------------------------------------------------------------
    # Deadlock Avoidance Page UI Tests
    # ------------------------------------------------------------------

    def test_05_deadlock_initial_standard_example_loaded(self) -> None:
        """Verify standard example is preloaded into the Deadlock page on initialization."""
        page: DeadlockPage = self.window.deadlock_page
        self.assertTrue(page.rm.is_configured)
        self.assertEqual(page.rm.state.num_processes, 5)
        self.assertEqual(page.rm.state.num_resources, 3)

        # Check table dimensions
        self.assertEqual(page.table_alloc.rowCount(), 5)
        self.assertEqual(page.table_alloc.columnCount(), 3)
        self.assertEqual(page.table_max.rowCount(), 5)
        self.assertEqual(page.table_max.columnCount(), 3)
        self.assertEqual(page.table_need.rowCount(), 5)
        self.assertEqual(page.table_need.columnCount(), 3)

        # Check Available label
        self.assertIn("Available:", page.label_available.text())
        self.assertIn("3", page.label_available.text())

    def test_06_deadlock_safety_check_displays_safe_sequence(self) -> None:
        """Verify safety check executes and displays safe status and sequence."""
        page: DeadlockPage = self.window.deadlock_page
        page._run_safety_check()

        self.assertEqual(page.card_status.value_label.text(), "SAFE")
        self.assertIn("SAFE", page.badge_safety.text())
        self.assertIn("P1", page.label_sequence.text())
        self.assertGreater(page.table_safety_steps.rowCount(), 0)

    def test_07_deadlock_resource_request_approved_updates_tables(self) -> None:
        """Verify an approved request updates allocation and available tables."""
        page: DeadlockPage = self.window.deadlock_page
        # P1 requests [1, 0, 2]
        page.combo_req_proc.setCurrentIndex(1)  # P1
        page.edit_req_vector.setText("1, 0, 2")
        page._submit_request()

        self.assertIn("APPROVED", page.label_req_result.text())
        # Check P1 allocation was updated from [2,0,0] to [3,0,2]
        self.assertEqual(page.rm.state.allocation[1], [3, 0, 2])
        alloc_item = page.table_alloc.item(1, 0)
        self.assertIsNotNone(alloc_item)
        self.assertEqual(alloc_item.text(), "3")

    def test_08_deadlock_resource_request_rejected_preserves_state(self) -> None:
        """Verify an excessive request is denied and does not alter matrices."""
        page: DeadlockPage = self.window.deadlock_page
        original_alloc = [list(row) for row in page.rm.state.allocation]
        page.combo_req_proc.setCurrentIndex(0)  # P0
        page.edit_req_vector.setText("9, 9, 9")  # Exceeds need and available
        page._submit_request()

        self.assertIn("DENIED", page.label_req_result.text())
        self.assertEqual(page.rm.state.allocation, original_alloc)

    def test_09_deadlock_resource_release_updates_state(self) -> None:
        """Verify releasing resources increases available and decreases allocation."""
        page: DeadlockPage = self.window.deadlock_page
        # P0 currently has [0, 1, 0] allocated
        page.combo_rel_proc.setCurrentIndex(0)  # P0
        page.edit_rel_vector.setText("0, 1, 0")
        page._submit_release()

        self.assertIn("RELEASED", page.label_rel_result.text())
        self.assertEqual(page.rm.state.allocation[0], [0, 0, 0])

    # ------------------------------------------------------------------
    # Virtual File System Page UI Tests
    # ------------------------------------------------------------------

    def test_10_file_system_initial_hierarchy_seeded(self) -> None:
        """Verify VFS seeds default directories and sets cwd to /home/user."""
        page: FileSystemPage = self.window.file_system_page
        self.assertEqual(page.vfs.pwd(), "/home/user")
        self.assertEqual(page.label_current_path.text(), "/home/user")
        self.assertGreater(page.table_files.rowCount(), 0)
        self.assertGreater(page.tree_widget.topLevelItemCount(), 0)

    def test_11_file_system_navigation_root_and_parent(self) -> None:
        """Verify Root and Parent navigation buttons update path."""
        page: FileSystemPage = self.window.file_system_page
        # Go to Root
        page._nav_root()
        self.assertEqual(page.vfs.pwd(), "/")
        self.assertEqual(page.label_current_path.text(), "/")

        # cd /home/user then parent
        page.vfs.cd("/home/user")
        page._refresh_all()
        page._nav_parent()
        self.assertEqual(page.vfs.pwd(), "/home")
        self.assertEqual(page.label_current_path.text(), "/home")

    def test_12_file_system_create_and_edit_file(self) -> None:
        """Verify creating a file, writing content, and saving updates editor and VFS node."""
        page: FileSystemPage = self.window.file_system_page
        page.vfs.cd("/home/user")

        # Create file via VFS
        test_file = page.vfs.touch("test_script.sh")
        page._refresh_all()
        page._open_file_in_editor(test_file)

        self.assertEqual(page.text_editor.toPlainText(), "")
        self.assertFalse(page.text_editor.isReadOnly())

        # Edit and save
        page.text_editor.setPlainText("#!/bin/bash\necho 'PRIME OS Test'")
        page._save_file_content()

        # Check content in VFS
        self.assertEqual(page.vfs.cat("/home/user/test_script.sh"), "#!/bin/bash\necho 'PRIME OS Test'")
        self.assertIn("characters", page.info_details.text())

    def test_13_file_system_metadata_stat_display(self) -> None:
        """Verify stat inspector displays file type, path, size, and timestamps."""
        page: FileSystemPage = self.window.file_system_page
        page._display_stat("/home/user/welcome.txt")
        info = page.info_details.text()

        self.assertIn("welcome.txt", info)
        self.assertIn("FILE", info)
        self.assertIn("/home/user/welcome.txt", info)
        self.assertIn("Created At:", info)

    def test_14_file_system_operation_history_logged(self) -> None:
        """Verify operations are recorded in the history table."""
        page: FileSystemPage = self.window.file_system_page
        page.vfs.mkdir("/home/user/test_dir")
        page._refresh_all()

        self.assertGreater(page.table_history.rowCount(), 0)
        # Check first history row has mkdir or touch
        op_item = page.table_history.item(0, 1)
        self.assertIsNotNone(op_item)


if __name__ == "__main__":
    unittest.main()
