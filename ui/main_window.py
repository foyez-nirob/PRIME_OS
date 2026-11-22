"""Main window for PRIME OS."""

from typing import Dict, Optional
from ui.qt_compat import (
    Qt, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QStackedWidget
)
from ui.components.sidebar import Sidebar
from ui.components.header import Header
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
from core.process.process_manager import ProcessManager
from core.shell.models import ShellContext
from ui.themes.theme_manager import ThemeManager, ThemeMode


class MainWindow(QMainWindow):
    """PRIME OS primary desktop application window."""

    PAGE_METADATA = {
        "dashboard": {
            "title": "System Dashboard",
            "desc": "Simulated system overview and module navigation directory.",
        },
        "process": {
            "title": "Process Management",
            "desc": "Process Control Block (PCB) lifecycle and state transition simulation.",
            "icon": "⚙",
            "algorithms": [
                "Process Control Block (PCB) state tracking (PID, priority, registers)",
                "State machine transitions: New, Ready, Running, Terminated",
                "Dynamic process creation, dispatching, and termination queue models"
            ],
            "viz": "State Transition Graph & Active Process Table"
        },
        "cpu": {
            "title": "CPU Scheduling",
            "desc": "Process execution scheduling, time slices, and waiting time analytics.",
            "icon": "⚡",
            "algorithms": [
                "First-Come, First-Served (FCFS) non-preemptive scheduler",
                "Shortest Job First (SJF) non-preemptive scheduler",
                "Round Robin (RR) with configurable time quantum",
                "Waiting time, turnaround time, and response time metrics"
            ],
            "viz": "Interactive Gantt Chart & Timeline Track"
        },
        "memory": {
            "title": "Memory Management",
            "desc": "Contiguous memory partitioning, allocation policies, and fragmentation.",
            "icon": "💾",
            "algorithms": [
                "First-Fit partition allocation strategy",
                "Best-Fit partition allocation strategy",
                "Worst-Fit partition allocation strategy",
                "Dynamic deallocation and free block coalescing",
                "Internal and external fragmentation tracking"
            ],
            "viz": "Linear Memory Partition Map & Heatmap"
        },
        "virtual_memory": {
            "title": "Virtual Memory",
            "desc": "Demand paging, page frame replacement policies, and page fault analytics.",
            "icon": "📄",
            "algorithms": [
                "First-In, First-Out (FIFO) page replacement",
                "Least Recently Used (LRU) page replacement",
                "Configurable physical frame slots (3-8 frames)",
                "Page hit counter, page fault ratio, and reference string parser"
            ],
            "viz": "Frame Slot Matrix Grid & Hit/Fault Stream"
        },
        "deadlock": {
            "title": "Deadlock Avoidance",
            "desc": "Resource allocation safety evaluation via Dijkstra's Banker's Algorithm.",
            "icon": "🔒",
            "algorithms": [
                "Allocation, Maximum, Need, and Available matrices/vectors",
                "Safe sequence derivation and deadlock vulnerability check",
                "Dynamic resource request validation and speculative rollback"
            ],
            "viz": "Matrix Table View & Safe Sequence Vector Sequence"
        },
        "file_system": {
            "title": "Virtual File System",
            "desc": "In-memory hierarchical directory tree and file node management.",
            "icon": "📁",
            "algorithms": [
                "Hierarchical in-memory directory tree (root, directories, files)",
                "mkdir (create directory), touch (create file), ls (list), rm (remove)",
                "Strict isolation guarantee: zero host filesystem modification"
            ],
            "viz": "Hierarchical File Tree Visualizer & Node Explorer"
        },
        "disk": {
            "title": "Disk Scheduling",
            "desc": "Magnetic disk head track trajectory and seek distance optimization.",
            "icon": "💿",
            "algorithms": [
                "First-Come, First-Served (FCFS) disk head scheduler",
                "Shortest Seek Time First (SSTF) disk head scheduler",
                "SCAN (Elevator) boundary traversal scheduler",
                "Total head movement (cylinders) and seek distance analytics"
            ],
            "viz": "2D Cylinder Seek Trajectory Plot (PyQtGraph)"
        },
        "security": {
            "title": "Protection & Security",
            "desc": "Multi-user role modeling, file ownership, and access control matrix.",
            "icon": "🛡",
            "algorithms": [
                "Simulated users (root, student, guest) and group roles",
                "Unix-style Read, Write, Execute (rwx) bitmask permissions",
                "Access control authorization checks on simulated VFS operations"
            ],
            "viz": "Access Control Matrix & Permission Inspector"
        },
        "shell": {
            "title": "Command-Line Shell",
            "desc": "Interactive simulator terminal emulator executing core commands.",
            "icon": "💻",
            "algorithms": [
                "Terminal command parser, argument tokenizer, and history buffer",
                "Direct dispatcher bindings: help, clear, ps, run, kill, mkdir, touch, ls, rm",
                "Standard simulated output and error streams"
            ],
            "viz": "Interactive Terminal Console Widget"
        },
    }

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("PRIME OS — Interactive Operating System Simulator")
        self.resize(1200, 800)
        self.setMinimumSize(960, 640)

        self._pages: Dict[str, QWidget] = {}
        self._setup_ui()

    def _setup_ui(self) -> None:
        # Central container
        central_widget = QWidget(self)
        central_widget.setObjectName("central_widget")
        self.setCentralWidget(central_widget)

        root_layout = QHBoxLayout(central_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Left Sidebar (220px fixed)
        self.sidebar = Sidebar(self)
        self.sidebar.page_selected.connect(self.navigate_to_page)
        root_layout.addWidget(self.sidebar)

        # Right Content Area (Vertical: Header + Stacked Pages)
        content_container = QWidget(self)
        content_layout = QVBoxLayout(content_container)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        # Header
        self.header = Header(self)
        content_layout.addWidget(self.header)

        # Stacked Pages
        self.stacked_widget = QStackedWidget(self)
        content_layout.addWidget(self.stacked_widget)

        root_layout.addWidget(content_container)

        # Initialize and register all 10 pages
        self._init_pages()

        # Display initial dashboard page
        self.navigate_to_page("dashboard")

    def _init_pages(self) -> None:
        # 1. Dashboard Page
        dashboard = DashboardPage(self)
        dashboard.module_requested.connect(self.navigate_to_page)
        self._register_page("dashboard", dashboard)

        # 2. Process Management Page (Fully Functional Module)
        self.process_manager = ProcessManager()
        self.process_page = ProcessPage(process_manager=self.process_manager, parent=self)
        self._register_page("process", self.process_page)

        # 3. CPU Scheduling Page (Fully Functional Module)
        self.cpu_page = CPUPage(process_manager=self.process_manager, parent=self)
        self._register_page("cpu", self.cpu_page)

        # 4. Contiguous Memory Management Page (Fully Functional Module)
        self.memory_page = MemoryPage(process_manager=self.process_manager, parent=self)
        self._register_page("memory", self.memory_page)

        # 5. Virtual Memory Page (Fully Functional Module)
        self.virtual_memory_page = VirtualMemoryPage(parent=self)
        self._register_page("virtual_memory", self.virtual_memory_page)

        # 6. Deadlock Avoidance Page (Fully Functional Module)
        self.deadlock_page = DeadlockPage(parent=self)
        self._register_page("deadlock", self.deadlock_page)

        # 7. Virtual File System Page (Fully Functional Module)
        self.file_system_page = FileSystemPage(parent=self)
        self._register_page("file_system", self.file_system_page)

        # 8. Disk Scheduling Page (Fully Functional Module)
        self.disk_page = DiskPage(parent=self)
        self._register_page("disk", self.disk_page)

        # 9. Protection and Security Page (Fully Functional Module)
        self.security_page = SecurityPage(parent=self)
        self._register_page("security", self.security_page)

        # 10. Command-Line Shell Page (Fully Functional Module)
        shell_ctx = ShellContext(
            process_manager=self.process_manager,
            file_system=self.file_system_page.vfs,
            security_manager=self.security_page.sm,
            memory_manager=self.memory_page.memory_manager,
            resource_manager=self.deadlock_page.rm,
        )
        self.shell_page = ShellPage(context=shell_ctx, parent=self)
        self._register_page("shell", self.shell_page)

    def _register_page(self, page_id: str, widget: QWidget) -> None:
        self._pages[page_id] = widget
        self.stacked_widget.addWidget(widget)

    def navigate_to_page(self, page_id: str) -> None:
        """Switch the visible page and synchronize header and sidebar."""
        if page_id not in self._pages:
            return

        target_widget = self._pages[page_id]
        if hasattr(target_widget, "refresh"):
            target_widget.refresh()

        self.stacked_widget.setCurrentWidget(target_widget)
        self.sidebar.set_active_page(page_id)

        meta = self.PAGE_METADATA.get(page_id, {"title": page_id, "desc": ""})
        self.header.set_page_info(meta["title"], meta["desc"])
