"""Pages package for PRIME OS."""

from ui.pages.dashboard_page import DashboardPage
from ui.pages.module_placeholder_page import ModulePlaceholderPage
from ui.pages.process_page import ProcessPage
from ui.pages.cpu_page import CPUPage
from ui.pages.memory_page import MemoryPage
from ui.pages.virtual_memory_page import VirtualMemoryPage
from ui.pages.deadlock_page import DeadlockPage
from ui.pages.file_system_page import FileSystemPage
from ui.pages.disk_page import DiskPage
from ui.pages.security_page import SecurityPage
from ui.pages.shell_page import ShellPage

__all__ = [
    "DashboardPage",
    "ModulePlaceholderPage",
    "ProcessPage",
    "CPUPage",
    "MemoryPage",
    "VirtualMemoryPage",
    "DeadlockPage",
    "FileSystemPage",
    "DiskPage",
    "SecurityPage",
    "ShellPage",
]
