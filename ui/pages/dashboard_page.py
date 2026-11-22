"""System Dashboard page for PRIME OS."""

from typing import Optional, Callable
from ui.qt_compat import (
    Signal, Qt, QWidget, QVBoxLayout, QLabel, QFrame, QHBoxLayout, QGridLayout,
    QScrollArea, QPushButton, QSizePolicy
)
from ui.components.stat_card import StatCard


class DashboardPage(QWidget):
    """System Dashboard displaying simulated metrics and module overviews."""

    module_requested = Signal(str)

    MODULE_DEFINITIONS = [
        ("process", "Process Management", "⚙", "PCB lifecycle, creation, dispatching, and state transitions (New, Ready, Running, Terminated)."),
        ("cpu", "CPU Scheduling", "⚡", "FCFS, Non-preemptive SJF, Round Robin, Gantt chart visualization, and turnaround metrics."),
        ("memory", "Memory Management", "💾", "Contiguous allocation strategies (First-Fit, Best-Fit, Worst-Fit) and fragmentation tracking."),
        ("virtual_memory", "Virtual Memory", "📄", "FIFO and LRU page replacement, configurable page frames, hit/fault ratio analytics."),
        ("deadlock", "Deadlock Avoidance", "🔒", "Dijkstra's Banker's Algorithm, safe sequence evaluation, and resource request granting."),
        ("file_system", "Virtual File System", "📁", "Simulated in-memory hierarchical directory tree supporting mkdir, touch, ls, and rm."),
        ("disk", "Disk Scheduling", "💿", "FCFS, SSTF, and SCAN disk head algorithms with track trajectory visualization."),
        ("security", "Protection & Security", "🛡", "Simulated user roles, file ownership, Unix-style rwx permissions, and access control."),
        ("shell", "Command-Line Shell", "💻", "Interactive simulator terminal emulator executing ps, run, kill, mkdir, ls, and touch."),
    ]

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self) -> None:
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        # Scroll area for clean desktop responsiveness
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Welcome Card
        welcome_card = QFrame()
        welcome_card.setProperty("class", "content_card")
        welcome_layout = QVBoxLayout(welcome_card)
        welcome_layout.setContentsMargins(20, 20, 20, 20)
        welcome_layout.setSpacing(8)

        welcome_title = QLabel("PRIME OS — Interactive Operating System Simulator")
        welcome_title.setObjectName("page_heading")

        welcome_desc = QLabel(
            "An educational desktop simulator designed for computer science instruction. "
            "Explore process lifecycles, CPU scheduling, memory partitioning, virtual paging, "
            "deadlock avoidance, storage geometry, and access control through interactive visual models."
        )
        welcome_desc.setObjectName("page_subheading")
        welcome_desc.setWordWrap(True)

        disclaimer = QLabel(
            "Notice: All metrics, processes, memory blocks, and file nodes exist strictly within "
            "the user-space Python simulation model and do not monitor or modify your host machine."
        )
        disclaimer.setStyleSheet("font-size: 11px; color: #475569; font-style: italic; margin-top: 4px;")
        disclaimer.setWordWrap(True)

        welcome_layout.addWidget(welcome_title)
        welcome_layout.addWidget(welcome_desc)
        welcome_layout.addWidget(disclaimer)
        layout.addWidget(welcome_card)

        # Summary Stat Cards Row
        stat_row = QHBoxLayout()
        stat_row.setSpacing(16)

        self.card_processes = StatCard(
            title="Simulated Processes",
            value="0 Active",
            subtitle="Ready for creation in Module 2",
            tag="SIMULATED"
        )
        self.card_memory = StatCard(
            title="Memory Allocation",
            value="0 / 1024 KB",
            subtitle="Partitions unallocated",
            tag="VIRTUAL"
        )
        self.card_paging = StatCard(
            title="Page Fault Ratio",
            value="0.0%",
            subtitle="Baseline unreferenced",
            tag="PAGING"
        )
        self.card_modules = StatCard(
            title="Active Modules",
            value="10 Defined",
            subtitle="Foundation active • Core pending",
            tag="ARCHITECTURE"
        )

        stat_row.addWidget(self.card_processes)
        stat_row.addWidget(self.card_memory)
        stat_row.addWidget(self.card_paging)
        stat_row.addWidget(self.card_modules)
        layout.addLayout(stat_row)

        # Module Directory Section Heading
        section_label = QLabel("Operating System Simulation Modules")
        section_label.setStyleSheet("font-size: 15px; font-weight: 700; margin-top: 8px;")
        layout.addWidget(section_label)

        # Modules Grid
        modules_grid = QGridLayout()
        modules_grid.setSpacing(16)

        for i, (mod_id, mod_title, icon, mod_desc) in enumerate(self.MODULE_DEFINITIONS):
            card = self._create_module_summary_card(mod_id, mod_title, icon, mod_desc)
            row = i // 3
            col = i % 3
            modules_grid.addWidget(card, row, col)

        layout.addLayout(modules_grid)
        layout.addStretch()

        scroll_area.setWidget(container)
        outer_layout.addWidget(scroll_area)

    def _create_module_summary_card(self, mod_id: str, title: str, icon: str, desc: str) -> QFrame:
        card = QFrame()
        card.setProperty("class", "module_card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(8)

        # Header Row
        header_row = QHBoxLayout()
        icon_label = QLabel(f"{icon}  {title}")
        icon_label.setStyleSheet("font-size: 13px; font-weight: 700;")
        header_row.addWidget(icon_label)
        header_row.addStretch()

        badge = QLabel("Pending")
        badge.setObjectName("badge_pending")
        header_row.addWidget(badge)
        card_layout.addLayout(header_row)

        # Description
        desc_label = QLabel(desc)
        desc_label.setStyleSheet("font-size: 11px; color: #475569;")
        desc_label.setWordWrap(True)
        card_layout.addWidget(desc_label)

        card_layout.addStretch()

        # Action Button
        btn = QPushButton("View Module Blueprint →")
        btn.setProperty("class", "btn_secondary")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(lambda: self.module_requested.emit(mod_id))
        card_layout.addWidget(btn)

        return card
