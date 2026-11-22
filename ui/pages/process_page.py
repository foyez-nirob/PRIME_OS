"""Process Management page for PRIME OS."""

from typing import Optional, Tuple
from core.process.process_state import ProcessState, InvalidStateTransitionError
from core.process.process import Process
from core.process.process_manager import ProcessManager
from ui.components.stat_card import StatCard
from ui.qt_compat import (
    Qt, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QLineEdit,
    QSpinBox, QFormLayout, QMessageBox, QAbstractItemView, QScrollArea, QSizePolicy
)


class StateBadge(QLabel):
    """Visual state indicator badge with theme-aware styling."""

    BADGE_CONFIG = {
        ProcessState.NEW: ("badge_new", "● New"),
        ProcessState.READY: ("badge_ready", "● Ready"),
        ProcessState.RUNNING: ("badge_running", "● Running"),
        ProcessState.TERMINATED: ("badge_terminated", "● Terminated"),
    }

    def __init__(self, state: ProcessState, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        obj_name, text = self.BADGE_CONFIG.get(state, ("status_badge", state.value))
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
        layout.setSpacing(16)

        # Dialog Title & Subtitle
        title_label = QLabel("Create Simulated Process")
        title_label.setStyleSheet("font-size: 16px; font-weight: 700;")
        layout.addWidget(title_label)

        sub_label = QLabel(
            "Enter process parameters. Newly created processes will enter the "
            "<b>New</b> state and receive a unique PID."
        )
        sub_label.setWordWrap(True)
        sub_label.setStyleSheet("font-size: 12px; color: #475569; margin-bottom: 4px;")
        layout.addWidget(sub_label)

        # Form layout
        form = QFormLayout()
        form.setSpacing(12)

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

        # Error / Validation message
        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color: #EF4444; font-size: 12px; font-weight: 600;")
        self.error_label.setWordWrap(True)
        self.error_label.setVisible(False)
        layout.addWidget(self.error_label)

        # Buttons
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
    """Process Management module view for PRIME OS."""

    def __init__(
        self,
        process_manager: Optional[ProcessManager] = None,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.manager = process_manager if process_manager is not None else ProcessManager()
        self._selected_pid: Optional[int] = None
        self._setup_ui()
        self.refresh()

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

        # 1. Header Section
        header_card = QFrame()
        header_card.setProperty("class", "content_card")
        header_layout = QHBoxLayout(header_card)
        header_layout.setContentsMargins(20, 16, 20, 16)
        header_layout.setSpacing(16)

        title_box = QVBoxLayout()
        title_box.setSpacing(4)
        title_label = QLabel("⚙  Process Management")
        title_label.setObjectName("page_heading")

        desc_label = QLabel(
            "Manage simulated processes, observe Process Control Block (PCB) states, "
            "and manually trigger canonical OS state transitions."
        )
        desc_label.setObjectName("page_subheading")
        desc_label.setWordWrap(True)

        title_box.addWidget(title_label)
        title_box.addWidget(desc_label)
        header_layout.addLayout(title_box)

        header_layout.addStretch()

        create_btn = QPushButton("+ Create Process")
        create_btn.setProperty("class", "btn_primary")
        create_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        create_btn.clicked.connect(self._open_create_dialog)
        header_layout.addWidget(create_btn)

        layout.addWidget(header_card)

        # 2. Process Summary Cards Row (5 Stat Cards)
        summary_row = QHBoxLayout()
        summary_row.setSpacing(12)

        self.card_total = StatCard(title="Total Processes", value="0", subtitle="In simulation", tag="TOTAL")
        self.card_new = StatCard(title="New", value="0", subtitle="Spawned", tag="NEW")
        self.card_ready = StatCard(title="Ready", value="0", subtitle="In queue", tag="READY")
        self.card_running = StatCard(title="Running", value="0", subtitle="On CPU", tag="RUNNING")
        self.card_terminated = StatCard(title="Terminated", value="0", subtitle="Finished", tag="TERMINATED")

        summary_row.addWidget(self.card_total)
        summary_row.addWidget(self.card_new)
        summary_row.addWidget(self.card_ready)
        summary_row.addWidget(self.card_running)
        summary_row.addWidget(self.card_terminated)
        layout.addLayout(summary_row)

        # 3. Process Table Section
        table_card = QFrame()
        table_card.setProperty("class", "content_card")
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(18, 18, 18, 18)
        table_layout.setSpacing(12)

        table_top_row = QHBoxLayout()
        table_title = QLabel("Simulated Process Table")
        table_title.setStyleSheet("font-size: 14px; font-weight: 700;")
        table_top_row.addWidget(table_title)
        table_top_row.addStretch()

        self.table_count_label = QLabel("0 processes")
        self.table_count_label.setStyleSheet("font-size: 12px; color: #475569;")
        table_top_row.addWidget(self.table_count_label)
        table_layout.addLayout(table_top_row)

        # Empty State Message
        self.empty_label = QLabel(
            "No simulated processes created yet. Click '+ Create Process' above to spawn a new process into the New state."
        )
        self.empty_label.setStyleSheet(
            "font-size: 13px; color: #64748B; padding: 32px; font-style: italic; background-color: #F8FAFC; border: 1px dashed #CBD5E1; border-radius: 8px;"
        )
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        table_layout.addWidget(self.empty_label)

        # Table Widget
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "PID", "Process Name", "State", "Arrival Time", "Priority", "Actions"
        ])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.itemSelectionChanged.connect(self._on_table_selection_changed)
        self.table.setMinimumHeight(220)
        table_layout.addWidget(self.table)

        layout.addWidget(table_card)

        # 4. Process Control Block (PCB) Details Inspector Card
        self.pcb_card = QFrame()
        self.pcb_card.setProperty("class", "content_card")
        self.pcb_layout = QVBoxLayout(self.pcb_card)
        self.pcb_layout.setContentsMargins(18, 18, 18, 18)
        self.pcb_layout.setSpacing(12)

        pcb_header_row = QHBoxLayout()
        self.pcb_title = QLabel("Process Control Block (PCB) Inspector")
        self.pcb_title.setStyleSheet("font-size: 14px; font-weight: 700;")
        pcb_header_row.addWidget(self.pcb_title)
        pcb_header_row.addStretch()

        self.pcb_badge_container = QHBoxLayout()
        pcb_header_row.addLayout(self.pcb_badge_container)
        self.pcb_layout.addLayout(pcb_header_row)

        # Content of PCB Inspector
        self.pcb_content = QWidget()
        self.pcb_grid = QVBoxLayout(self.pcb_content)
        self.pcb_grid.setContentsMargins(0, 0, 0, 0)
        self.pcb_grid.setSpacing(10)
        self.pcb_layout.addWidget(self.pcb_content)

        layout.addWidget(self.pcb_card)

        scroll_area.setWidget(container)
        outer_layout.addWidget(scroll_area)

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
        # 1. Update summary cards
        counts = self.manager.get_summary_counts()
        self.card_total.set_value(str(counts["total"]))
        self.card_new.set_value(str(counts["new"]))
        self.card_ready.set_value(str(counts["ready"]))
        self.card_running.set_value(str(counts["running"]))
        self.card_terminated.set_value(str(counts["terminated"]))

        # 2. Update process table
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

            # Col 0: PID
            pid_item = QTableWidgetItem(f"P{proc.pid}")
            pid_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            pid_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.table.setItem(row, 0, pid_item)

            # Col 1: Name
            name_item = QTableWidgetItem(proc.name)
            name_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.table.setItem(row, 1, name_item)

            # Col 2: State Badge
            badge_widget = QWidget()
            badge_layout = QHBoxLayout(badge_widget)
            badge_layout.setContentsMargins(6, 2, 6, 2)
            badge_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge_layout.addWidget(StateBadge(proc.state))
            self.table.setCellWidget(row, 2, badge_widget)

            # Col 3: Arrival Time
            arrival_item = QTableWidgetItem(f"{proc.arrival_time} ticks")
            arrival_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            arrival_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.table.setItem(row, 3, arrival_item)

            # Col 4: Priority
            priority_item = QTableWidgetItem(str(proc.priority))
            priority_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            priority_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.table.setItem(row, 4, priority_item)

            # Col 5: Actions
            actions_widget = self._create_actions_widget(proc)
            self.table.setCellWidget(row, 5, actions_widget)

        # Maintain or set selection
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
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        pid = proc.pid

        if proc.state == ProcessState.NEW:
            btn_ready = QPushButton("Move to Ready →")
            btn_ready.setProperty("class", "btn_action_primary")
            btn_ready.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_ready.clicked.connect(lambda: self._handle_transition(pid, ProcessState.READY))
            layout.addWidget(btn_ready)

        elif proc.state == ProcessState.READY:
            btn_run = QPushButton("Dispatch → Run")
            btn_run.setProperty("class", "btn_action_primary")
            btn_run.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_run.clicked.connect(lambda: self._handle_transition(pid, ProcessState.RUNNING))
            layout.addWidget(btn_run)

            btn_term = QPushButton("Terminate")
            btn_term.setProperty("class", "btn_danger")
            btn_term.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_term.clicked.connect(lambda: self._confirm_and_terminate(pid, proc.name))
            layout.addWidget(btn_term)

        elif proc.state == ProcessState.RUNNING:
            btn_yield = QPushButton("Yield → Ready")
            btn_yield.setProperty("class", "btn_action")
            btn_yield.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_yield.clicked.connect(lambda: self._handle_transition(pid, ProcessState.READY))
            layout.addWidget(btn_yield)

            btn_term = QPushButton("Terminate")
            btn_term.setProperty("class", "btn_danger")
            btn_term.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_term.clicked.connect(lambda: self._confirm_and_terminate(pid, proc.name))
            layout.addWidget(btn_term)

        elif proc.state == ProcessState.TERMINATED:
            lbl = QLabel("Terminated (Inactive)")
            lbl.setStyleSheet("color: #94A3B8; font-size: 11px; font-style: italic;")
            layout.addWidget(lbl)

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

    def _update_pcb_panel(self, proc: Optional[Process]) -> None:
        """Populate the PCB Details inspector panel."""
        # Clear existing content
        while self.pcb_grid.count():
            child = self.pcb_grid.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
            elif child.layout():
                while child.layout().count():
                    sub = child.layout().takeAt(0)
                    if sub.widget():
                        sub.widget().deleteLater()

        while self.pcb_badge_container.count():
            b = self.pcb_badge_container.takeAt(0)
            if b.widget():
                b.widget().deleteLater()

        if proc is None:
            self.pcb_title.setText("Process Control Block (PCB) Inspector")
            placeholder = QLabel("Select any process from the table above to inspect its Process Control Block (PCB).")
            placeholder.setStyleSheet("font-size: 12px; color: #64748B; font-style: italic; padding: 12px 0;")
            self.pcb_grid.addWidget(placeholder)
            return

        pcb = proc.pcb
        self.pcb_title.setText(f"Process Control Block (PCB) — PID: {pcb.pid} ({pcb.name})")
        self.pcb_badge_container.addWidget(StateBadge(pcb.state))

        # Two-column metadata grid
        grid_layout = QHBoxLayout()
        grid_layout.setSpacing(20)

        # Left column
        col1 = QVBoxLayout()
        col1.setSpacing(6)
        col1.addWidget(QLabel(f"<b>Process Identifier:</b> PID {pcb.pid}"))
        col1.addWidget(QLabel(f"<b>Process Name:</b> {pcb.name}"))
        col1.addWidget(QLabel(f"<b>Current State:</b> {pcb.state.value}"))
        col1.addWidget(QLabel(f"<b>Priority:</b> {pcb.priority}"))
        grid_layout.addLayout(col1)

        # Right column
        col2 = QVBoxLayout()
        col2.setSpacing(6)
        col2.addWidget(QLabel(f"<b>Arrival Time:</b> {pcb.arrival_time} ticks"))
        col2.addWidget(QLabel(f"<b>Program Counter (PC):</b> 0x{pcb.program_counter:04X}"))
        col2.addWidget(QLabel(f"<b>Memory Allocated:</b> {pcb.memory_limit_kb} KB"))
        regs = " | ".join(f"{k}={v}" for k, v in pcb.registers.items())
        col2.addWidget(QLabel(f"<b>CPU Registers:</b> {regs}"))
        grid_layout.addLayout(col2)

        self.pcb_grid.addLayout(grid_layout)

        # State Transition History Section
        history_title = QLabel("PCB State Transition History:")
        history_title.setStyleSheet("font-size: 12px; font-weight: 700; margin-top: 6px;")
        self.pcb_grid.addWidget(history_title)

        history_box = QFrame()
        history_box.setStyleSheet(
            "background-color: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px;"
        )
        history_layout = QVBoxLayout(history_box)
        history_layout.setContentsMargins(6, 6, 6, 6)
        history_layout.setSpacing(4)

        for entry in pcb.state_history:
            from_st, to_st, tick = entry
            if from_st == to_st:
                text = f"• Tick {tick}: Initialized in <b>[{to_st.value}]</b>"
            else:
                text = f"• Tick {tick}: Transitioned <b>[{from_st.value}]</b> → <b>[{to_st.value}]</b>"
            lbl = QLabel(text)
            lbl.setStyleSheet("font-size: 11px; color: #334155;")
            history_layout.addWidget(lbl)

        self.pcb_grid.addWidget(history_box)
