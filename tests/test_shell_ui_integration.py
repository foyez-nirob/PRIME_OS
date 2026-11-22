"""UI and Integration tests for Command-Line Shell in PRIME OS."""

import os
import unittest
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from ui.qt_compat import QApplication
from ui.main_window import MainWindow
from ui.pages.shell_page import ShellPage
from ui.pages.module_placeholder_page import ModulePlaceholderPage
from core.process.process_state import ProcessState


class TestShellUIIntegration(unittest.TestCase):
    """Integration test suite ensuring Shell page and its shared context work correctly."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance()
        if cls.app is None:
            cls.app = QApplication([])

    def setUp(self) -> None:
        self.window = MainWindow()

    def tearDown(self) -> None:
        self.window.close()

    def test_01_shell_page_registered_and_not_placeholder(self) -> None:
        """Verify Shell page is an instance of ShellPage, not ModulePlaceholderPage."""
        page = self.window._pages.get("shell")
        self.assertIsNotNone(page, "Page 'shell' must be registered in MainWindow._pages")
        self.assertIsInstance(page, ShellPage, "Page 'shell' must be an instance of ShellPage")
        self.assertNotIsInstance(page, ModulePlaceholderPage, "Page 'shell' must not be a placeholder")

    def test_02_navigation_to_shell_page(self) -> None:
        """Verify navigate_to_page switches active stacked widget to the shell page."""
        self.window.navigate_to_page("shell")
        self.assertIs(self.window.stacked_widget.currentWidget(), self.window.shell_page)

    def test_03_shell_ui_elements_exist(self) -> None:
        """Verify all mandatory UI components exist on ShellPage."""
        page: ShellPage = self.window.shell_page
        self.assertIsNotNone(page.terminal_output)
        self.assertIsNotNone(page.cmd_input)
        self.assertIsNotNone(page._prompt_label)
        self.assertIsNotNone(page._stat_user)
        self.assertIsNotNone(page._stat_cmds)
        self.assertIsNotNone(page._stat_exit)
        self.assertIsNotNone(page._stat_cwd)

    def test_04_execute_help_command(self) -> None:
        """Verify executing 'help' produces usage documentation in terminal."""
        page: ShellPage = self.window.shell_page
        page.cmd_input.setText("help")
        page._on_execute()

        output = page.terminal_output.toPlainText()
        self.assertIn("help", output)
        self.assertIn("PRIME OS Shell", output)
        self.assertEqual(page._last_exit_code, 0)

    def test_05_clear_terminal(self) -> None:
        """Verify clear button clears terminal output and re-prints banner."""
        page: ShellPage = self.window.shell_page
        page.cmd_input.setText("whoami")
        page._on_execute()
        self.assertIn("student1", page.terminal_output.toPlainText())

        page._on_clear()
        plain = page.terminal_output.toPlainText()
        self.assertIn("Command-Line Shell v1.0", plain)
        self.assertNotIn("whoami", plain)

    def test_06_shared_state_process_creation_and_kill(self) -> None:
        """Verify 'run' and 'kill' in shell directly affect shared ProcessManager."""
        page: ShellPage = self.window.shell_page
        initial_count = len(self.window.process_manager.get_all_processes())

        # Create process via shell
        page.cmd_input.setText("run --name shell_task --burst 7 --arrival 0 --priority 2")
        page._on_execute()
        self.assertEqual(len(self.window.process_manager.get_all_processes()), initial_count + 1)

        procs = self.window.process_manager.get_all_processes()
        new_proc = [p for p in procs if p.name == "shell_task"][0]
        self.assertEqual(new_proc.burst_time, 7)

        # Terminate process via shell
        page.cmd_input.setText(f"kill {new_proc.pid}")
        page._on_execute()
        self.assertEqual(new_proc.state, ProcessState.TERMINATED)

    def test_07_shared_state_filesystem_operations(self) -> None:
        """Verify VFS commands in shell directly affect shared VirtualFileSystem."""
        page: ShellPage = self.window.shell_page
        vfs = self.window.file_system_page.vfs

        # mkdir
        page.cmd_input.setText("mkdir /shell_demo")
        page._on_execute()
        self.assertIsNotNone(vfs.get_node("/shell_demo"))

        # touch and write
        page.cmd_input.setText("touch /shell_demo/hello.txt")
        page._on_execute()
        page.cmd_input.setText("write /shell_demo/hello.txt Test content from shell UI")
        page._on_execute()

        node = vfs.get_node("/shell_demo/hello.txt")
        self.assertIsNotNone(node)
        self.assertEqual(vfs.cat("/shell_demo/hello.txt"), "Test content from shell UI")

    def test_08_security_whoami_and_session(self) -> None:
        """Verify whoami reflects current user in SecurityManager."""
        page: ShellPage = self.window.shell_page
        page.cmd_input.setText("whoami")
        page._on_execute()
        self.assertIn("student1", page.terminal_output.toPlainText())

    def test_09_all_ten_modules_are_non_placeholders(self) -> None:
        """Final audit verification: all 10 modules are functional pages."""
        all_modules = [
            "dashboard", "process", "cpu", "memory", "virtual_memory",
            "deadlock", "file_system", "disk", "security", "shell"
        ]
        for mod_id in all_modules:
            widget = self.window._pages.get(mod_id)
            self.assertIsNotNone(widget, f"Module '{mod_id}' must be registered")
            self.assertNotIsInstance(
                widget,
                ModulePlaceholderPage,
                f"Module '{mod_id}' must NOT be a placeholder"
            )


if __name__ == "__main__":
    unittest.main()
