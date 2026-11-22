"""Unit tests for Command-Line Shell core in PRIME OS."""

import unittest
from core.process.process_manager import ProcessManager
from core.file_system.file_system import VirtualFileSystem
from core.security.security_manager import SecurityManager
from core.memory.memory_manager import MemoryManager
from core.deadlock.resource_manager import ResourceManager
from core.shell.models import ShellContext
from core.shell.shell import Shell


class TestShellCore(unittest.TestCase):
    """Test suite covering command parsing, execution, and module dispatching."""

    def setUp(self) -> None:
        self.pm = ProcessManager()
        self.vfs = VirtualFileSystem()
        self.sm = SecurityManager()
        self.mm = MemoryManager(1000)
        self.rm = ResourceManager()
        self.rm.load_standard_example()

        self.context = ShellContext(
            process_manager=self.pm,
            file_system=self.vfs,
            security_manager=self.sm,
            memory_manager=self.mm,
            resource_manager=self.rm,
        )
        self.shell = Shell(self.context)

    # 1. Empty and Whitespace Input
    def test_01_empty_input(self) -> None:
        res = self.shell.execute("")
        self.assertTrue(res.success)
        self.assertEqual(res.output, "")

        res_spaces = self.shell.execute("    ")
        self.assertTrue(res_spaces.success)

    # 2. General Commands: Help, Clear, History, Exit
    def test_02_help_command(self) -> None:
        res = self.shell.execute("help")
        self.assertTrue(res.success)
        self.assertIn("PRIME OS Shell", res.output)
        self.assertIn("Process Management", res.output)

        res_detail = self.shell.execute("help run")
        self.assertTrue(res_detail.success)
        self.assertIn("--burst", res_detail.output)

    def test_03_clear_command(self) -> None:
        res = self.shell.execute("clear")
        self.assertTrue(res.success)
        self.assertTrue(res.clear_requested)

    def test_04_history_command(self) -> None:
        self.shell.execute("whoami")
        self.shell.execute("pwd")
        res = self.shell.execute("history")
        self.assertTrue(res.success)
        self.assertIn("whoami", res.output)
        self.assertIn("pwd", res.output)

    def test_05_exit_command(self) -> None:
        res = self.shell.execute("exit")
        self.assertTrue(res.success)
        self.assertTrue(res.exit_requested)

    # 3. Case Insensitivity
    def test_06_case_insensitivity(self) -> None:
        res1 = self.shell.execute("WHOAMI")
        self.assertTrue(res1.success)
        res2 = self.shell.execute("pWd")
        self.assertTrue(res2.success)

    # 4. Unknown Command
    def test_07_unknown_command(self) -> None:
        res = self.shell.execute("foobar_command")
        self.assertFalse(res.success)
        self.assertIn("command not found", res.error)

    # 5. Process Management: run, ps, kill
    def test_08_process_management_flow(self) -> None:
        # Create via run with flags
        res_run = self.shell.execute("run --name test_proc --burst 5 --arrival 0 --priority 2")
        self.assertTrue(res_run.success)
        self.assertIn("created with PID 1", res_run.output)
        self.assertEqual(len(self.pm.get_all_processes()), 1)

        # Inspect via ps
        res_ps = self.shell.execute("ps")
        self.assertTrue(res_ps.success)
        self.assertIn("test_proc", res_ps.output)
        self.assertIn("New", res_ps.output)

        # Create positional
        self.shell.execute("run worker 8 1 3")
        self.assertEqual(len(self.pm.get_all_processes()), 2)

        # Kill PID 1
        res_kill = self.shell.execute("kill 1")
        self.assertTrue(res_kill.success)
        self.assertIn("Terminated", res_kill.output)
        all_procs = {p.pid: p for p in self.pm.get_all_processes()}
        self.assertEqual(all_procs[1].state.value, "Terminated")

    # 6. Virtual File System: mkdir, touch, write, cat, ls, cd, rm
    def test_09_vfs_flow(self) -> None:
        # pwd
        res_pwd = self.shell.execute("pwd")
        self.assertTrue(res_pwd.success)
        self.assertEqual(res_pwd.output, "/")

        # mkdir
        res_mkdir = self.shell.execute("mkdir /docs")
        self.assertTrue(res_mkdir.success)

        # touch with quotes
        res_touch = self.shell.execute("touch '/docs/my note.txt'")
        self.assertTrue(res_touch.success)

        # write
        res_write = self.shell.execute("write '/docs/my note.txt' Hello World from Shell!")
        self.assertTrue(res_write.success)

        # cat
        res_cat = self.shell.execute("cat '/docs/my note.txt'")
        self.assertTrue(res_cat.success)
        self.assertEqual(res_cat.output, "Hello World from Shell!")

        # ls
        res_ls = self.shell.execute("ls /docs")
        self.assertTrue(res_ls.success)
        self.assertIn("my note.txt", res_ls.output)

        # cd
        res_cd = self.shell.execute("cd /docs")
        self.assertTrue(res_cd.success)
        self.assertEqual(self.vfs.pwd(), "/docs")

        # rm
        res_rm = self.shell.execute("rm 'my note.txt'")
        self.assertTrue(res_rm.success)
        res_ls2 = self.shell.execute("ls")
        self.assertNotIn("my note.txt", res_ls2.output)

    # 7. Subsystem Status: whoami, security, memory, disk, deadlock
    def test_10_subsystems_status(self) -> None:
        res_who = self.shell.execute("whoami")
        self.assertTrue(res_who.success)
        self.assertIn("student1", res_who.output)

        res_sec = self.shell.execute("security")
        self.assertTrue(res_sec.success)
        self.assertIn("Active Session", res_sec.output)

        res_mem = self.shell.execute("memory")
        self.assertTrue(res_mem.success)
        self.assertIn("Total Memory:", res_mem.output)

        res_disk = self.shell.execute("disk sstf")
        self.assertTrue(res_disk.success)
        self.assertIn("Total Head Movement:  236", res_disk.output)

        res_dl = self.shell.execute("deadlock")
        self.assertTrue(res_dl.success)
        self.assertIn("Safety Status:    SAFE", res_dl.output)

    # 8. Unclosed Quotes Syntax Error
    def test_11_unclosed_quotes(self) -> None:
        res = self.shell.execute("write 'unclosed file text")
        self.assertFalse(res.success)
        self.assertIn("Syntax error", res.error)


if __name__ == "__main__":
    unittest.main()
