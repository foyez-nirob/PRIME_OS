"""System Dashboard page for PRIME OS."""

from typing import Optional, Dict, Any
from ui.qt_compat import (
    Signal, Qt, QWidget, QVBoxLayout, QLabel, QFrame, QHBoxLayout,
    QScrollArea, QPushButton, QSize, QPainter, QColor, QPen, QBrush
)
from ui.components.stat_card import StatCard
from ui.components.telemetry_strip import TelemetryStrip
from ui.components.icons import render_icon
from ui.themes.theme_manager import ThemeManager


class _ProportionalBar(QWidget):
    """Inline horizontal utilization bar painted with ThemeManager tokens."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(10)
        self._ratio: float = 0.0
        self._theme_mgr = ThemeManager.get_instance()
        self._theme_mgr.theme_changed.connect(lambda _m: self.update())

    def set_ratio(self, ratio: float) -> None:
        self._ratio = max(0.0, min(1.0, ratio))
        self.update()

    def paintEvent(self, event: object) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = self._theme_mgr.tokens
        w, h = self.width(), self.height()

        p.setPen(QPen(QColor(t["border"]), 1))
        p.setBrush(QBrush(QColor(t["surface_subtle"])))
        p.drawRoundedRect(0, 0, w - 1, h - 1, 3, 3)

        if self._ratio > 0:
            fill_w = max(4, int((w - 2) * self._ratio))
            p.setPen(Qt.PenStyle.NoPen if hasattr(Qt, "PenStyle") else 0)
            p.setBrush(QBrush(QColor(t["accent"])))
            p.drawRoundedRect(1, 1, fill_w, h - 2, 2, 2)
        p.end()


class DashboardPage(QWidget):
    """Editorial System Dashboard displaying live simulated subsystem telemetry and module directory."""

    module_requested = Signal(str)

    MODULE_DEFINITIONS = [
        ("process", "Process Management", "process", "PCB lifecycle, creation, dispatching, and state transitions (New, Ready, Running, Terminated)."),
        ("cpu", "CPU Scheduling", "cpu", "FCFS, Non-preemptive SJF, Round Robin, Gantt timeline visualization, and turnaround analytics."),
        ("memory", "Memory Management", "memory", "Contiguous allocation strategies (First-Fit, Best-Fit, Worst-Fit) and fragmentation tracking."),
        ("virtual_memory", "Virtual Memory", "vm", "FIFO and LRU page replacement, configurable page frames, and hit/fault ratio analytics."),
        ("deadlock", "Deadlock Avoidance", "deadlock", "Dijkstra's Banker's Algorithm, safe sequence derivation, and request rollback evaluation."),
        ("file_system", "Virtual File System", "filesystem", "Simulated in-memory hierarchical directory tree supporting mkdir, touch, ls, write, and rm."),
        ("disk", "Disk Scheduling", "disk", "FCFS, SSTF, SCAN, C-SCAN, LOOK, and C-LOOK track trajectory optimization."),
        ("security", "Protection & Security", "security", "Simulated user roles, group ownership, Unix rwx permissions, and access control audit."),
        ("shell", "Command-Line Shell", "shell", "Integrated terminal emulator executing ps, run, kill, mkdir, touch, ls, cat, and status commands."),
    ]

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._sources: Dict[str, Any] = {}
        self._module_status_labels: Dict[str, QLabel] = {}
        self._module_buttons: list[tuple[QPushButton, str]] = []
        self._theme_mgr = ThemeManager.get_instance()
        self._setup_ui()
        self._theme_mgr.theme_changed.connect(lambda _m: self._refresh_icons())

    def set_telemetry_sources(
        self,
        process_manager: Any = None,
        memory_manager: Any = None,
        virtual_memory_page: Any = None,
        file_system: Any = None,
        security_manager: Any = None,
        resource_manager: Any = None,
    ) -> None:
        """Connect Dashboard read-only views to active MainWindow shared simulator instances."""
        self._sources = {
            "pm": process_manager,
            "mm": memory_manager,
            "vm_page": virtual_memory_page,
            "vfs": file_system,
            "sm": security_manager,
            "rm": resource_manager,
        }
        self.refresh()

    def _setup_ui(self) -> None:
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 18, 20, 22)
        layout.setSpacing(16)

        # 1. Editorial Masthead
        header_row = QHBoxLayout()
        header_row.setSpacing(14)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        welcome_title = QLabel("PRIME OS — Kernel & Subsystem Overview")
        welcome_title.setObjectName("page_heading")

        welcome_desc = QLabel(
            "User-space operating system architecture workbench. Processes, memory partitions, "
            "page frames, virtual files, and security policies execute deterministically in simulation memory."
        )
        welcome_desc.setObjectName("page_subheading")
        welcome_desc.setWordWrap(True)

        title_col.addWidget(welcome_title)
        title_col.addWidget(welcome_desc)
        header_row.addLayout(title_col, stretch=1)

        quick_shell_btn = QPushButton("Open Terminal")
        quick_shell_btn.setProperty("class", "btn_primary")
        quick_shell_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        quick_shell_btn.clicked.connect(lambda _c=False: self.module_requested.emit("shell"))
        header_row.addWidget(quick_shell_btn)

        layout.addLayout(header_row)

        # 2. Inline Hairline-Divided Telemetry Strip
        self.card_processes = StatCard(title="Active Processes", value="0", subtitle="0 New · 0 Ready · 0 Run")
        self.card_memory = StatCard(title="Memory Allocated", value="0 / 1000 u", subtitle="0.0% physical capacity")
        self.card_paging = StatCard(title="Page Fault Ratio", value="0.0%", subtitle="Awaiting reference trace")
        self.card_modules = StatCard(title="Active Session", value="student1", subtitle="10 modules operational")

        strip = TelemetryStrip([
            self.card_processes,
            self.card_memory,
            self.card_paging,
            self.card_modules,
        ])
        layout.addWidget(strip)

        # 3. Asymmetric Split: Left Module Index (56%) | Right Live Subsystem Telemetry (44%)
        split = QHBoxLayout()
        split.setSpacing(14)

        dir_frame = QFrame()
        dir_frame.setProperty("class", "content_card")
        dir_layout = QVBoxLayout(dir_frame)
        dir_layout.setContentsMargins(14, 12, 14, 12)
        dir_layout.setSpacing(6)

        dir_head = QHBoxLayout()
        dir_title = QLabel("Operating System Modules")
        dir_title.setProperty("class", "section_title")
        dir_head.addWidget(dir_title)
        dir_head.addStretch()
        dir_count = QLabel("9 Subsystems")
        dir_count.setProperty("class", "mono_label")
        dir_head.addWidget(dir_count)
        dir_layout.addLayout(dir_head)

        rule = QFrame()
        rule.setProperty("class", "hairline_h")
        dir_layout.addWidget(rule)

        for idx, (mod_id, mod_title, icon_key, mod_desc) in enumerate(self.MODULE_DEFINITIONS):
            row_widget = self._create_module_index_row(mod_id, mod_title, icon_key, mod_desc)
            dir_layout.addWidget(row_widget)
            if idx < len(self.MODULE_DEFINITIONS) - 1:
                sep = QFrame()
                sep.setProperty("class", "hairline_h")
                dir_layout.addWidget(sep)

        split.addWidget(dir_frame, stretch=56)

        right_col = QVBoxLayout()
        right_col.setSpacing(14)

        mem_card = QFrame()
        mem_card.setProperty("class", "content_card")
        mem_layout = QVBoxLayout(mem_card)
        mem_layout.setContentsMargins(14, 12, 14, 12)
        mem_layout.setSpacing(8)

        mem_hdr = QHBoxLayout()
        mem_t = QLabel("Contiguous Memory Allocation")
        mem_t.setProperty("class", "section_title")
        self.lbl_mem_pct = QLabel("0.0%")
        self.lbl_mem_pct.setProperty("class", "mono_label")
        mem_hdr.addWidget(mem_t)
        mem_hdr.addStretch()
        mem_hdr.addWidget(self.lbl_mem_pct)
        mem_layout.addLayout(mem_hdr)

        self.mem_bar = _ProportionalBar()
        mem_layout.addWidget(self.mem_bar)

        self.lbl_mem_detail = QLabel("1000 u free across 1 contiguous block.")
        self.lbl_mem_detail.setProperty("class", "muted_text")
        self.lbl_mem_detail.setWordWrap(True)
        mem_layout.addWidget(self.lbl_mem_detail)
        right_col.addWidget(mem_card)

        state_card = QFrame()
        state_card.setProperty("class", "content_card")
        state_layout = QVBoxLayout(state_card)
        state_layout.setContentsMargins(14, 12, 14, 12)
        state_layout.setSpacing(8)

        st_title = QLabel("Kernel Subsystem Snapshot")
        st_title.setProperty("class", "section_title")
        state_layout.addWidget(st_title)

        self.lbl_proc_breakdown = QLabel("Processes: 0 Total (New 0 · Ready 0 · Run 0 · Term 0)")
        self.lbl_proc_breakdown.setProperty("class", "mono_well")
        self.lbl_proc_breakdown.setWordWrap(True)
        state_layout.addWidget(self.lbl_proc_breakdown)

        self.lbl_vfs_snapshot = QLabel("VFS Working Dir: /home/user (0 dirs, 0 files)")
        self.lbl_vfs_snapshot.setProperty("class", "mono_well")
        self.lbl_vfs_snapshot.setWordWrap(True)
        state_layout.addWidget(self.lbl_vfs_snapshot)

        self.lbl_deadlock_snapshot = QLabel("Banker's State: SAFE · Session: student1")
        self.lbl_deadlock_snapshot.setProperty("class", "status_banner")
        self.lbl_deadlock_snapshot.setProperty("status", "safe")
        self.lbl_deadlock_snapshot.setWordWrap(True)
        state_layout.addWidget(self.lbl_deadlock_snapshot)

        quick_row = QHBoxLayout()
        quick_row.setSpacing(8)
        btn_proc = QPushButton("Spawn Process")
        btn_proc.setProperty("class", "btn_secondary")
        btn_proc.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_proc.clicked.connect(lambda _c=False: self.module_requested.emit("process"))
        quick_row.addWidget(btn_proc)

        btn_vfs = QPushButton("Browse Files")
        btn_vfs.setProperty("class", "btn_secondary")
        btn_vfs.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_vfs.clicked.connect(lambda _c=False: self.module_requested.emit("file_system"))
        quick_row.addWidget(btn_vfs)
        state_layout.addLayout(quick_row)

        right_col.addWidget(state_card)

        notice_card = QFrame()
        notice_card.setProperty("class", "accent_callout")
        notice_layout = QVBoxLayout(notice_card)
        notice_layout.setContentsMargins(14, 10, 14, 10)
        notice_layout.setSpacing(4)

        n_title = QLabel("Strict User-Space Isolation")
        n_title.setProperty("class", "section_title")
        n_body = QLabel(
            "Commands and module operations mutate shared in-memory simulation objects directly "
            "without altering host files, host processes, or system security settings."
        )
        n_body.setProperty("class", "muted_text")
        n_body.setWordWrap(True)
        notice_layout.addWidget(n_title)
        notice_layout.addWidget(n_body)
        right_col.addWidget(notice_card)

        right_col.addStretch()
        split.addLayout(right_col, stretch=44)

        layout.addLayout(split)
        layout.addStretch()

        scroll_area.setWidget(container)
        outer_layout.addWidget(scroll_area)

    def _create_module_index_row(self, mod_id: str, title: str, icon_key: str, desc: str) -> QWidget:
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(2, 5, 2, 5)
        row_layout.setSpacing(8)

        icon_btn = QPushButton()
        icon_btn.setProperty("class", "btn_ghost")
        icon_btn.setFixedSize(26, 26)
        if hasattr(icon_btn, "setIconSize"):
            icon_btn.setIconSize(QSize(15, 15))
            icon_btn.setIcon(render_icon(icon_key, color=self._theme_mgr.tokens["accent"], size=15))
        icon_btn.clicked.connect(lambda _c=False, m=mod_id: self.module_requested.emit(m))
        self._module_buttons.append((icon_btn, icon_key))
        row_layout.addWidget(icon_btn)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(1)
        t_lbl = QLabel(title)
        t_lbl.setProperty("class", "section_title")
        d_lbl = QLabel(desc)
        d_lbl.setProperty("class", "muted_text")
        d_lbl.setWordWrap(True)
        text_col.addWidget(t_lbl)
        text_col.addWidget(d_lbl)
        row_layout.addLayout(text_col, stretch=1)

        status_lbl = QLabel("Ready")
        status_lbl.setProperty("class", "mono_label")
        self._module_status_labels[mod_id] = status_lbl
        row_layout.addWidget(status_lbl)

        open_btn = QPushButton("Open →")
        open_btn.setProperty("class", "btn_action")
        open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        open_btn.clicked.connect(lambda _c=False, m=mod_id: self.module_requested.emit(m))
        row_layout.addWidget(open_btn)

        return row

    def _refresh_icons(self) -> None:
        col = self._theme_mgr.tokens["accent"]
        for btn, key in self._module_buttons:
            if hasattr(btn, "setIcon"):
                btn.setIcon(render_icon(key, color=col, size=15))

    def refresh(self) -> None:
        """Synchronize telemetry strip and subsystem snapshots with shared MainWindow state."""
        pm = self._sources.get("pm")
        mm = self._sources.get("mm")
        vm_page = self._sources.get("vm_page")
        vfs = self._sources.get("vfs")
        sm = self._sources.get("sm")
        rm = self._sources.get("rm")

        if pm is not None:
            c = pm.get_summary_counts()
            active = c["new"] + c["ready"] + c["running"]
            self.card_processes.set_value(f"{c['total']}")
            self.card_processes.set_subtitle(f"{c['new']} New · {c['ready']} Ready · {c['running']} Run")
            self.lbl_proc_breakdown.setText(
                f"Processes: {c['total']} Total (New {c['new']} · Ready {c['ready']} · "
                f"Run {c['running']} · Term {c['terminated']})"
            )
            if "process" in self._module_status_labels:
                self._module_status_labels["process"].setText(f"{active} active")

        if mm is not None:
            st = mm.get_statistics()
            self.card_memory.set_value(f"{st.total_allocated} / {st.total_memory} u")
            self.card_memory.set_subtitle(f"{st.memory_utilization:.1f}% allocated · {st.free_block_count} hole(s)")
            self.lbl_mem_pct.setText(f"{st.memory_utilization:.1f}%")
            self.mem_bar.set_ratio(st.memory_utilization / 100.0)
            self.lbl_mem_detail.setText(
                f"{st.total_free} u free across {st.free_block_count} block(s); "
                f"largest contiguous block: {st.largest_free_block} u."
            )
            if "memory" in self._module_status_labels:
                self._module_status_labels["memory"].setText(f"{st.memory_utilization:.0f}% used")

        if vm_page is not None and getattr(vm_page, "_current_result", None) is not None:
            res = vm_page._current_result
            self.card_paging.set_value(f"{res.fault_ratio:.1f}%")
            self.card_paging.set_subtitle(f"{res.total_faults} faults / {res.total_references} refs ({res.algorithm.value})")
            if "virtual_memory" in self._module_status_labels:
                self._module_status_labels["virtual_memory"].setText(f"{res.hit_ratio:.0f}% hit")

        if vfs is not None:
            cwd = vfs.pwd()
            def _count_nodes(node: Any) -> tuple[int, int, int]:
                if node.is_file:
                    return (0, 1, node.size)
                d, f, b = (1, 0, 0)
                for ch in node.children.values():
                    cd, cf, cb = _count_nodes(ch)
                    d += cd
                    f += cf
                    b += cb
                return (d, f, b)
            dirs, files, _bytes = _count_nodes(vfs.root)
            self.lbl_vfs_snapshot.setText(f"VFS Working Dir: {cwd} ({dirs} dirs, {files} files)")
            if "file_system" in self._module_status_labels:
                self._module_status_labels["file_system"].setText(f"{files} files")

        user = sm.current_username if sm is not None else "student1"
        self.card_modules.set_value(user)
        self.card_modules.set_subtitle("10 / 10 modules active")

        safe_txt = "Not configured"
        is_safe = True
        if rm is not None and rm.is_configured:
            safety = rm.check_safety()
            is_safe = safety.is_safe
            safe_txt = "SAFE" if is_safe else "UNSAFE"
            if "deadlock" in self._module_status_labels:
                self._module_status_labels["deadlock"].setText(safe_txt)

        self.lbl_deadlock_snapshot.setText(f"Banker's State: {safe_txt} · Session: {user}")
        self.lbl_deadlock_snapshot.setProperty("status", "safe" if is_safe else "unsafe")
        self.lbl_deadlock_snapshot.style().unpolish(self.lbl_deadlock_snapshot)
        self.lbl_deadlock_snapshot.style().polish(self.lbl_deadlock_snapshot)

        if "security" in self._module_status_labels:
            self._module_status_labels["security"].setText(user)
