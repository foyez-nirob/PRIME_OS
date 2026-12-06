"""Process Management page for PRIME OS."""

from typing import Optional, Tuple
from core.process.process_state import ProcessState, InvalidStateTransitionError
from core.process.process import Process
from core.process.process_manager import ProcessManager
from ui.components.stat_card import StatCard
from ui.components.telemetry_strip import TelemetryStrip
from ui.components.icons import render_icon
from ui.themes.theme_manager import ThemeManager
from ui.qt_compat import (
    Qt, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QFrame, QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QLineEdit,
    QSpinBox, QFormLayout, QMessageBox, QAbstractItemView, QScrollArea,
    QSplitter, QSizePolicy, QSize
)


class StateBadge(QLabel):
    """Visual state indicator badge with theme-aware styling."""

    BADGE_CONFIG = {
        ProcessState.NEW: ("badge_new", "NEW"),
        ProcessState.READY: ("badge_ready", "READY"),
        ProcessState.RUNNING: ("badge_running", "RUNNING"),
        ProcessState.TERMINATED: ("badge_terminated", "TERMINATED"),
    }

    def __init__(self, state: ProcessState, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        obj_name, text = self.BADGE_CONFIG.get(state, ("badge_ready", state.value))
        self.setObjectName(obj_name)
        self.setText(text)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)


class CreateProcessDialog(QDialog):
    """Modal dialog for creating a simulated process with input validation."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Create New Process — PRIME OS")
        self.setFixedWidth(420)
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title_label = QLabel("Create Simulated Process")
        title_label.setProperty("class", "section_title")
        layout.addWidget(title_label)

        sub_label = QLabel(
            "Enter process parameters. Newly created processes enter the "
            "New state and receive a unique sequential PID."
        )
        sub_label.setWordWrap(True)
        sub_label.setProperty("class", "muted_text")
        layout.addWidget(sub_label)

        form = QFormLayout()
        form.setSpacing(10)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("e.g. Browser, FileDownloader, TextEditor")
        form.addRow("Process Name:", self.name_input)

        self.arrival_input = QSpinBox()
        self.arrival_input.setRange(0, 10000)
        self.arrival_input.setValue(0)
        form.addRow("Arrival Time (ticks):", self.arrival_input)

        self.priority_input = QSpinBox()
        self.priority_input.setRange(1, 99)
        self.priority_input.setValue(1)
        form.addRow("Priority (1-99):", self.priority_input)

        self.memory_input = QSpinBox()
        self.memory_input.setRange(16, 4096)
        self.memory_input.setValue(64)
        form.addRow("Memory Size (KB):", self.memory_input)

        layout.addLayout(form)

        self.error_label = QLabel("")
        self.error_label.setProperty("class", "status_banner")
        self.error_label.setProperty("status", "error")
        self.error_label.setWordWrap(True)
        self.error_label.setVisible(False)
        layout.addWidget(self.error_label)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        btn_layout.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setProperty("class", "btn_secondary")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        submit_btn = QPushButton("Create Process")
        submit_btn.setProperty("class", "btn_primary")
        submit_btn.clicked.connect(self._validate_and_submit)
        btn_layout.addWidget(submit_btn)

        layout.addLayout(btn_layout)

    def _validate_and_submit(self) -> None:
        name = self.name_input.text().strip()
        if not name:
            self.error_label.setText("Process name cannot be empty.")
            self.error_label.setVisible(True)
            return

        self.error_label.setVisible(False)
        self.accept()

    def get_data(self) -> Tuple[str, int, int, int]:
        """Return (name, arrival_time, priority, memory_kb)."""
        return (
            self.name_input.text().strip(),
            self.arrival_input.value(),
            self.priority_input.value(),
            self.memory_input.value(),
        )


class ProcessPage(QWidget):
    """Process Management module view for PRIME OS (Master-Detail Split Workbench)."""

    def __init__(
        self,
        process_manager: Optional[ProcessManager] = None,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.manager = process_manager if process_manager is not None else ProcessManager()
        self._selected_pid: Optional[int] = None
        self._theme_mgr = ThemeManager.get_instance()
        self._setup_ui()
        self._theme_mgr.theme_changed.connect(self._sync_theme_icons)
        self.refresh()

    def _setup_ui(self) -> None:
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 18, 20, 20)
        layout.setSpacing(14)

        # 1. Top Command Toolbar
        toolbar_card = QFrame()
        toolbar_card.setProperty("class", "content_card")
        toolbar_layout = QHBoxLayout(toolbar_card)
        toolbar_layout.setContentsMargins(16, 12, 16, 12)
        toolbar_layout.setSpacing(12)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_label = QLabel("Process Lifecycle & Control Blocks")
        title_label.setProperty("class", "section_title")
        desc_label = QLabel(
            "Spawn simulated processes, inspect live PCB registers, and trigger OS state transitions."
        )
        desc_label.setProperty("class", "muted_text")
        desc_label.setWordWrap(True)
        title_box.addWidget(title_label)
        title_box.addWidget(desc_label)
        toolbar_layout.addLayout(title_box, stretch=1)

        self.create_btn = QPushButton("+ Create Process")
        self.create_btn.setProperty("class", "btn_primary")
        self.create_btn.setIconSize(QSize(15, 15))
        self.create_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.create_btn.clicked.connect(self._open_create_dialog)
        toolbar_layout.addWidget(self.create_btn)

        layout.addWidget(toolbar_card)

        # 2. 5-Cell Hairline Telemetry Strip
        self.card_total = StatCard(title="Total", value="0", subtitle="Simulated")
        self.card_new = StatCard(title="New", value="0", subtitle="Spawned")
        self.card_ready = StatCard(title="Ready", value="0", subtitle="Queued")
        self.card_running = StatCard(title="Running", value="0", subtitle="Dispatched")
        self.card_terminated = StatCard(title="Terminated", value="0", subtitle="Retired")

        strip = TelemetryStrip([
            self.card_total,
            self.card_new,
            self.card_ready,
            self.card_running,
            self.card_terminated,
        ])
        layout.addWidget(strip)

        # 3. Master-Detail Split Workbench (Process Table | Persistent PCB Inspector)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        # Left: Process Table Card
        table_card = QFrame()
        table_card.setProperty("class", "content_card")
        table_card.setMinimumWidth(420)
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(16, 14, 16, 16)
        table_layout.setSpacing(10)

        table_top_row = QHBoxLayout()
        table_title = QLabel("Simulated Process Table")
        table_title.setProperty("class", "section_title")
        table_top_row.addWidget(table_title)
        table_top_row.addStretch()

        self.table_count_label = QLabel("0 processes")
        self.table_count_label.setProperty("class", "mono_label")
        table_top_row.addWidget(self.table_count_label)
        table_layout.addLayout(table_top_row)

        self.empty_label = QLabel(
            "No simulated processes created yet. Click '+ Create Process' above to spawn one."
        )
        self.empty_label.setProperty("class", "empty_state")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setWordWrap(True)
        table_layout.addWidget(self.empty_label)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "PID", "Process Name", "State", "Arrival", "Pri", "Actions"
        ])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(44)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.itemSelectionChanged.connect(self._on_table_selection_changed)
        self.table.setMinimumHeight(280)
        table_layout.addWidget(self.table, stretch=1)

        splitter.addWidget(table_card)

        # Right: Persistent PCB Inspector Drawer
        self.pcb_card = QFrame()
        self.pcb_card.setProperty("class", "content_card")
        self.pcb_card.setMinimumWidth(260)
        self.pcb_layout = QVBoxLayout(self.pcb_card)
        self.pcb_layout.setContentsMargins(16, 14, 16, 16)
        self.pcb_layout.setSpacing(12)

        pcb_header_row = QHBoxLayout()
        self.pcb_title = QLabel("Process Control Block (PCB) Inspector")
        self.pcb_title.setProperty("class", "section_title")
        self.pcb_title.setWordWrap(True)
        pcb_header_row.addWidget(self.pcb_title, stretch=1)

        self.pcb_badge_container = QHBoxLayout()
        pcb_header_row.addLayout(self.pcb_badge_container)
        self.pcb_layout.addLayout(pcb_header_row)

        self.pcb_content = QWidget()
        self.pcb_grid = QVBoxLayout(self.pcb_content)
        self.pcb_grid.setContentsMargins(0, 0, 0, 0)
        self.pcb_grid.setSpacing(10)
        self.pcb_layout.addWidget(self.pcb_content, stretch=1)

        splitter.addWidget(self.pcb_card)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)

        layout.addWidget(splitter, stretch=1)

        scroll_area.setWidget(container)
        outer_layout.addWidget(scroll_area)
        self._sync_theme_icons()

    def _sync_theme_icons(self, *_args: object) -> None:
        self.create_btn.setIcon(render_icon("process", self._theme_mgr.tokens["surface"], 15))

    def _open_create_dialog(self) -> None:
        """Open the Create Process modal dialog and spawn process upon confirmation."""
        dialog = CreateProcessDialog(self)
        if dialog.exec():
            name, arrival, priority, memory = dialog.get_data()
            proc = self.manager.create_process(
                name=name,
                arrival_time=arrival,
                priority=priority,
                memory_limit_kb=memory,
            )
            self._selected_pid = proc.pid
            self.refresh()

    def refresh(self) -> None:
        """Update summary cards, process table, and PCB inspector from actual ProcessManager data."""
        counts = self.manager.get_summary_counts()
        self.card_total.set_value(str(counts["total"]))
        self.card_new.set_value(str(counts["new"]))
        self.card_ready.set_value(str(counts["ready"]))
        self.card_running.set_value(str(counts["running"]))
        self.card_terminated.set_value(str(counts["terminated"]))

        processes = self.manager.get_all_processes()
        self.table_count_label.setText(f"{len(processes)} process{'es' if len(processes) != 1 else ''}")

        if not processes:
            self.empty_label.setVisible(True)
            self.table.setVisible(False)
            self._update_pcb_panel(None)
            return

        self.empty_label.setVisible(False)
        self.table.setVisible(True)
        self.table.setRowCount(len(processes))

        selected_row = -1
        for row, proc in enumerate(processes):
            if self._selected_pid == proc.pid:
                selected_row = row

            pid_item = QTableWidgetItem(f"P{proc.pid}")
            pid_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            pid_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.table.setItem(row, 0, pid_item)

            name_item = QTableWidgetItem(proc.name)
            name_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.table.setItem(row, 1, name_item)

            badge_widget = QWidget()
            badge_layout = QHBoxLayout(badge_widget)
            badge_layout.setContentsMargins(6, 2, 6, 2)
            badge_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge_layout.addWidget(StateBadge(proc.state))
            self.table.setCellWidget(row, 2, badge_widget)

            arrival_item = QTableWidgetItem(f"{proc.arrival_time}t")
            arrival_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            arrival_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.table.setItem(row, 3, arrival_item)

            priority_item = QTableWidgetItem(str(proc.priority))
            priority_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            priority_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.table.setItem(row, 4, priority_item)

            actions_widget = self._create_actions_widget(proc)
            self.table.setCellWidget(row, 5, actions_widget)

        if selected_row >= 0:
            self.table.selectRow(selected_row)
            self._update_pcb_panel(self.manager.get_process(self._selected_pid))
        elif processes:
            self._selected_pid = processes[0].pid
            self.table.selectRow(0)
            self._update_pcb_panel(processes[0])
        else:
            self._update_pcb_panel(None)

    def _create_actions_widget(self, proc: Process) -> QWidget:
        """Create contextual action buttons based on current process state."""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        def _fit_btn(btn: QPushButton) -> None:
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setMinimumHeight(26)
            if hasattr(btn, "sizeHint"):
                btn.setMinimumWidth(btn.sizeHint().width() + 6)

        pid = proc.pid

        if proc.state == ProcessState.NEW:
            btn_ready = QPushButton("Ready")
            btn_ready.setProperty("class", "btn_action_primary")
            _fit_btn(btn_ready)
            btn_ready.clicked.connect(lambda: self._handle_transition(pid, ProcessState.READY))
            layout.addWidget(btn_ready)

        elif proc.state == ProcessState.READY:
            btn_run = QPushButton("Dispatch")
            btn_run.setProperty("class", "btn_action_primary")
            _fit_btn(btn_run)
            btn_run.clicked.connect(lambda: self._handle_transition(pid, ProcessState.RUNNING))
            layout.addWidget(btn_run)

            btn_term = QPushButton("Kill")
            btn_term.setProperty("class", "btn_danger")
            _fit_btn(btn_term)
            btn_term.clicked.connect(lambda: self._confirm_and_terminate(pid, proc.name))
            layout.addWidget(btn_term)

        elif proc.state == ProcessState.RUNNING:
            btn_yield = QPushButton("Yield")
            btn_yield.setProperty("class", "btn_action")
            _fit_btn(btn_yield)
            btn_yield.clicked.connect(lambda: self._handle_transition(pid, ProcessState.READY))
            layout.addWidget(btn_yield)

            btn_term = QPushButton("Kill")
            btn_term.setProperty("class", "btn_danger")
            _fit_btn(btn_term)
            btn_term.clicked.connect(lambda: self._confirm_and_terminate(pid, proc.name))
            layout.addWidget(btn_term)

        elif proc.state == ProcessState.TERMINATED:
            lbl = QLabel("Retired")
            lbl.setProperty("class", "muted_text")
            layout.addWidget(lbl)

        if hasattr(widget, "sizeHint"):
            widget.setMinimumWidth(widget.sizeHint().width() + 4)
        return widget

    def _handle_transition(self, pid: int, target: ProcessState) -> None:
        try:
            self.manager.transition_process(pid, target)
            self._selected_pid = pid
            self.refresh()
        except InvalidStateTransitionError as err:
            QMessageBox.warning(self, "Invalid Transition", str(err))

    def _confirm_and_terminate(self, pid: int, name: str) -> None:
        res = QMessageBox.question(
            self,
            "Confirm Process Termination",
            f"Are you sure you want to terminate simulated process P{pid} ('{name}')?\n"
            "This operation cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if res == QMessageBox.StandardButton.Yes:
            try:
                self.manager.terminate_process(pid)
                self._selected_pid = pid
                self.refresh()
            except InvalidStateTransitionError as err:
                QMessageBox.warning(self, "Termination Error", str(err))

    def _on_table_selection_changed(self) -> None:
        row = self.table.currentRow()
        if row >= 0:
            item = self.table.item(row, 0)
            if item:
                pid_str = item.text().replace("P", "")
                try:
                    pid = int(pid_str)
                    self._selected_pid = pid
                    self._update_pcb_panel(self.manager.get_process(pid))
                except ValueError:
                    pass

    def _clear_layout(self, target_layout: object) -> None:
        while target_layout.count():
            child = target_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
            elif child.layout():
                self._clear_layout(child.layout())

    def _update_pcb_panel(self, proc: Optional[Process]) -> None:
        """Populate the PCB Details inspector panel using theme-aware components."""
        self._clear_layout(self.pcb_grid)
        self._clear_layout(self.pcb_badge_container)

        if proc is None:
            self.pcb_title.setText("PCB Inspector")
            placeholder = QLabel(
                "Select a process from the table to inspect its Process Control Block (PCB), registers, and timeline."
            )
            placeholder.setProperty("class", "muted_text")
            placeholder.setWordWrap(True)
            self.pcb_grid.addWidget(placeholder)
            self.pcb_grid.addStretch()
            return

        pcb = proc.pcb
        self.pcb_title.setText(f"PCB — PID: {pcb.pid} ({pcb.name})")
        self.pcb_badge_container.addWidget(StateBadge(pcb.state))

        # Structured key-value summary well
        meta_well = QFrame()
        meta_well.setProperty("class", "inset_well")
        meta_grid = QGridLayout(meta_well)
        meta_grid.setContentsMargins(12, 10, 12, 10)
        meta_grid.setSpacing(8)

        fields = [
            ("PID", f"P{pcb.pid}"),
            ("State", pcb.state.value),
            ("Priority", str(pcb.priority)),
            ("Arrival", f"{pcb.arrival_time} ticks"),
            ("Program Counter", f"0x{pcb.program_counter:04X}"),
            ("Memory Limit", f"{pcb.memory_limit_kb} KB"),
        ]
        for idx, (k, v) in enumerate(fields):
            r = idx // 2
            c = (idx % 2) * 2
            kl = QLabel(k)
            kl.setProperty("class", "field_label")
            vl = QLabel(v)
            vl.setProperty("class", "mono_label")
            meta_grid.addWidget(kl, r, c)
            meta_grid.addWidget(vl, r, c + 1)

        self.pcb_grid.addWidget(meta_well)

        # CPU Registers
        reg_lbl = QLabel("CPU Registers")
        reg_lbl.setProperty("class", "field_label")
        self.pcb_grid.addWidget(reg_lbl)

        regs_text = "   ".join(f"{k}={v}" for k, v in pcb.registers.items()) or "None"
        regs_well = QLabel(regs_text)
        regs_well.setProperty("class", "mono_well")
        regs_well.setWordWrap(True)
        self.pcb_grid.addWidget(regs_well)

        # State Transition Timeline
        history_title = QLabel("State Transition Timeline")
        history_title.setProperty("class", "field_label")
        self.pcb_grid.addWidget(history_title)

        history_box = QFrame()
        history_box.setProperty("class", "inset_well")
        history_layout = QVBoxLayout(history_box)
        history_layout.setContentsMargins(10, 8, 10, 8)
        history_layout.setSpacing(4)

        for entry in pcb.state_history:
            from_st, to_st, tick = entry
            if from_st == to_st:
                text = f"t={tick:>2}  INIT -> {to_st.value}"
            else:
                text = f"t={tick:>2}  {from_st.value} -> {to_st.value}"
            lbl = QLabel(text)
            lbl.setProperty("class", "mono_label")
            history_layout.addWidget(lbl)

        self.pcb_grid.addWidget(history_box)
        self.pcb_grid.addStretch()
