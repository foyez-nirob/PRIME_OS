"""CPU Scheduling page for PRIME OS."""

from typing import List, Optional, Tuple
from core.process.process import Process
from core.process.process_manager import ProcessManager
from core.scheduling.models import (
    SchedulingAlgorithm, GanttBlock, ProcessMetrics, SchedulingResult, ScheduleStepState
)
from core.scheduling.scheduler import CPUScheduler
from ui.components.stat_card import StatCard
from ui.components.telemetry_strip import TelemetryStrip
from ui.components.gantt_chart import GanttChartWidget
from ui.components.icons import render_icon
from ui.themes.theme_manager import ThemeManager
from ui.qt_compat import (
    Qt, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QLineEdit,
    QSpinBox, QFormLayout, QMessageBox, QComboBox, QSlider, QTimer,
    QScrollArea, QSplitter, QSize
)


def _polish(widget: QWidget) -> None:
    if hasattr(widget, "style") and widget.style() is not None:
        widget.style().unpolish(widget)
        widget.style().polish(widget)


class AddScheduleProcessDialog(QDialog):
    """Dialog for adding a process to the scheduling workload."""

    def __init__(self, next_pid: int = 1, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Add Process to Scheduling Workload")
        self.setFixedWidth(380)
        self._next_pid = next_pid
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        title = QLabel("Add Process to Workload")
        title.setProperty("class", "section_title")
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(10)

        self.name_input = QLineEdit()
        self.name_input.setText(f"Process-{self._next_pid}")
        form.addRow("Process Name:", self.name_input)

        self.arrival_input = QSpinBox()
        self.arrival_input.setRange(0, 500)
        self.arrival_input.setValue(0)
        form.addRow("Arrival Time:", self.arrival_input)

        self.burst_input = QSpinBox()
        self.burst_input.setRange(1, 100)
        self.burst_input.setValue(4)
        form.addRow("Burst Time:", self.burst_input)

        self.priority_input = QSpinBox()
        self.priority_input.setRange(1, 99)
        self.priority_input.setValue(1)
        form.addRow("Priority:", self.priority_input)

        layout.addLayout(form)

        self.error_label = QLabel("")
        self.error_label.setProperty("class", "status_banner")
        self.error_label.setProperty("status", "error")
        self.error_label.setVisible(False)
        layout.addWidget(self.error_label)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setProperty("class", "btn_secondary")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        add_btn = QPushButton("Add Process")
        add_btn.setProperty("class", "btn_primary")
        add_btn.clicked.connect(self._validate_and_submit)
        btn_row.addWidget(add_btn)

        layout.addLayout(btn_row)

    def _validate_and_submit(self) -> None:
        name = self.name_input.text().strip()
        if not name:
            self.error_label.setText("Process name cannot be empty.")
            self.error_label.setVisible(True)
            return
        self.error_label.setVisible(False)
        self.accept()

    def get_data(self) -> Tuple[str, int, int, int]:
        return (
            self.name_input.text().strip(),
            self.arrival_input.value(),
            self.burst_input.value(),
            self.priority_input.value(),
        )


class CPUPage(QWidget):
    """CPU Scheduling interactive simulation view (Academic Timeline Studio)."""

    SAMPLE_WORKLOAD = [
        ("P1", 0, 6, 2),
        ("P2", 1, 8, 1),
        ("P3", 2, 7, 3),
        ("P4", 3, 3, 4),
    ]

    def __init__(
        self,
        process_manager: Optional[ProcessManager] = None,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.process_manager = process_manager
        self.scheduler = CPUScheduler()
        self._workload: List[Process] = []
        self._next_pid: int = 1
        self._last_result: Optional[SchedulingResult] = None
        self._algo_buttons: List[QPushButton] = []
        self._theme_mgr = ThemeManager.get_instance()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_timer_tick)
        self._tick_interval_ms: int = 500

        self._setup_ui()
        self._theme_mgr.theme_changed.connect(self._sync_theme_icons)
        self.load_sample_workload()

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

        # 1. Top Command Strip
        ctrl_card = QFrame()
        ctrl_card.setProperty("class", "content_card")
        ctrl_layout = QVBoxLayout(ctrl_card)
        ctrl_layout.setContentsMargins(16, 12, 16, 12)
        ctrl_layout.setSpacing(10)

        # Row 1: Segmented Algorithm Selector, Quantum & Primary Run CTA
        row1 = QHBoxLayout()
        row1.setSpacing(8)

        algo_label = QLabel("Algorithm")
        algo_label.setProperty("class", "field_label")
        row1.addWidget(algo_label)

        # Synced QComboBox kept hidden for deterministic API/test access
        self.algo_combo = QComboBox()
        self.algo_combo.addItem("First-Come, First-Served (FCFS)", SchedulingAlgorithm.FCFS)
        self.algo_combo.addItem("Shortest Job First (SJF - Non-preemptive)", SchedulingAlgorithm.SJF)
        self.algo_combo.addItem("Round Robin (RR)", SchedulingAlgorithm.ROUND_ROBIN)
        self.algo_combo.currentIndexChanged.connect(self._on_algo_changed)
        self.algo_combo.setVisible(False)
        row1.addWidget(self.algo_combo)

        for idx, label in enumerate(("FCFS", "SJF (Non-Preemptive)", "Round Robin")):
            seg_btn = QPushButton(label)
            seg_btn.setProperty("class", "seg_btn")
            seg_btn.setProperty("active", "true" if idx == 0 else "false")
            seg_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            seg_btn.clicked.connect(lambda _c=False, i=idx: self._select_algo_index(i))
            self._algo_buttons.append(seg_btn)
            row1.addWidget(seg_btn)

        row1.addSpacing(6)
        self.quantum_label = QLabel("Quantum q")
        self.quantum_label.setProperty("class", "field_label")
        row1.addWidget(self.quantum_label)

        self.quantum_input = QSpinBox()
        self.quantum_input.setRange(1, 20)
        self.quantum_input.setValue(2)
        self.quantum_input.setFixedWidth(64)
        row1.addWidget(self.quantum_input)

        self.quantum_label.setVisible(False)
        self.quantum_input.setVisible(False)

        row1.addStretch()

        self.run_btn = QPushButton("Run Scheduling")
        self.run_btn.setProperty("class", "btn_primary")
        self.run_btn.setIconSize(QSize(14, 14))
        self.run_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.run_btn.clicked.connect(self.run_scheduling)
        row1.addWidget(self.run_btn)

        ctrl_layout.addLayout(row1)

        div_top = QFrame()
        div_top.setProperty("class", "hairline_h")
        ctrl_layout.addWidget(div_top)

        # Row 2: Workload Management
        row2 = QHBoxLayout()
        row2.setSpacing(8)

        add_proc_btn = QPushButton("+ Add Process")
        add_proc_btn.setProperty("class", "btn_secondary")
        add_proc_btn.clicked.connect(self._open_add_dialog)
        row2.addWidget(add_proc_btn)

        sample_btn = QPushButton("Sample Workload")
        sample_btn.setProperty("class", "btn_secondary")
        sample_btn.clicked.connect(self.load_sample_workload)
        row2.addWidget(sample_btn)

        import_btn = QPushButton("Import from PM")
        import_btn.setProperty("class", "btn_secondary")
        import_btn.clicked.connect(self.import_from_process_manager)
        row2.addWidget(import_btn)

        clear_btn = QPushButton("Clear Workload")
        clear_btn.setProperty("class", "btn_ghost")
        clear_btn.clicked.connect(self.clear_workload)
        row2.addWidget(clear_btn)

        row2.addStretch()
        self.workload_count_label = QLabel("0 processes in workload")
        self.workload_count_label.setProperty("class", "mono_label")
        row2.addWidget(self.workload_count_label)

        ctrl_layout.addLayout(row2)
        layout.addWidget(ctrl_card)

        # 2. Performance Telemetry Strip
        self.card_avg_wait = StatCard(title="Avg Wait", value="0.0 ms", subtitle="Per process")
        self.card_avg_ta = StatCard(title="Avg Turnaround", value="0.0 ms", subtitle="Arrival to done")
        self.card_avg_resp = StatCard(title="Avg Response", value="0.0 ms", subtitle="First dispatch")
        self.card_util = StatCard(title="CPU Util", value="0.0%", subtitle="Active ratio")
        self.card_throughput = StatCard(title="Throughput", value="0.00", subtitle="Procs / tick")

        metrics_strip = TelemetryStrip([
            self.card_avg_wait,
            self.card_avg_ta,
            self.card_avg_resp,
            self.card_util,
            self.card_throughput,
        ])
        layout.addWidget(metrics_strip)

        # 3. Focal Gantt Chart & Transport Dock
        gantt_card = QFrame()
        gantt_card.setProperty("class", "content_card")
        gantt_layout = QVBoxLayout(gantt_card)
        gantt_layout.setContentsMargins(16, 14, 16, 14)
        gantt_layout.setSpacing(10)

        gantt_header = QHBoxLayout()
        gantt_title = QLabel("Execution Gantt Chart")
        gantt_title.setProperty("class", "section_title")
        gantt_header.addWidget(gantt_title)
        gantt_header.addStretch()

        self.time_display_label = QLabel("Simulation Time: t = 0 / 0 ticks")
        self.time_display_label.setProperty("class", "mono_well")
        gantt_header.addWidget(self.time_display_label)
        gantt_layout.addLayout(gantt_header)

        self.gantt_chart = GanttChartWidget()
        gantt_layout.addWidget(self.gantt_chart)

        playback_row = QHBoxLayout()
        playback_row.setSpacing(8)

        self.btn_reset = QPushButton("Reset")
        self.btn_reset.setProperty("class", "btn_secondary")
        self.btn_reset.setIconSize(QSize(14, 14))
        self.btn_reset.clicked.connect(self.reset_simulation)
        playback_row.addWidget(self.btn_reset)

        self.btn_prev = QPushButton("Prev")
        self.btn_prev.setProperty("class", "btn_secondary")
        self.btn_prev.setIconSize(QSize(14, 14))
        self.btn_prev.clicked.connect(self.previous_step)
        playback_row.addWidget(self.btn_prev)

        self.btn_play = QPushButton("Play")
        self.btn_play.setProperty("class", "btn_action_primary")
        self.btn_play.setIconSize(QSize(14, 14))
        self.btn_play.setMinimumWidth(84)
        self.btn_play.clicked.connect(self.toggle_play)
        playback_row.addWidget(self.btn_play)

        self.btn_next = QPushButton("Next")
        self.btn_next.setProperty("class", "btn_secondary")
        self.btn_next.setIconSize(QSize(14, 14))
        self.btn_next.clicked.connect(self.next_step)
        playback_row.addWidget(self.btn_next)

        playback_row.addSpacing(14)

        speed_lbl = QLabel("Cadence")
        speed_lbl.setProperty("class", "field_label")
        playback_row.addWidget(speed_lbl)

        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(100, 1500)
        self.speed_slider.setValue(500)
        self.speed_slider.valueChanged.connect(self._on_speed_changed)
        self.speed_slider.setFixedWidth(120)
        playback_row.addWidget(self.speed_slider)

        self.speed_val_label = QLabel("500 ms")
        self.speed_val_label.setProperty("class", "mono_label")
        self.speed_val_label.setMinimumWidth(52)
        playback_row.addWidget(self.speed_val_label)

        playback_row.addStretch()
        gantt_layout.addLayout(playback_row)
        layout.addWidget(gantt_card)

        # 4. Asymmetric Lower Split: Metrics Table (64%) | Execution State Inspector (36%)
        lower_split = QSplitter(Qt.Orientation.Horizontal)
        lower_split.setChildrenCollapsible(False)

        results_card = QFrame()
        results_card.setProperty("class", "content_card")
        results_card.setMinimumWidth(420)
        results_layout = QVBoxLayout(results_card)
        results_layout.setContentsMargins(16, 14, 16, 14)
        results_layout.setSpacing(10)

        results_title = QLabel("Per-Process Scheduling Metrics")
        results_title.setProperty("class", "section_title")
        results_layout.addWidget(results_title)

        self.results_table = QTableWidget()
        self.results_table.setColumnCount(8)
        self.results_table.setHorizontalHeaderLabels([
            "PID", "Name", "Arr", "Burst", "Done", "TA", "Wait", "Resp"
        ])
        self.results_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.results_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for col in range(2, 8):
            self.results_table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.results_table.verticalHeader().setVisible(False)
        self.results_table.setAlternatingRowColors(True)
        self.results_table.setMinimumHeight(180)
        results_layout.addWidget(self.results_table, stretch=1)

        lower_split.addWidget(results_card)

        # Right: Execution State Inspector
        inspector_card = QFrame()
        inspector_card.setProperty("class", "content_card")
        inspector_card.setMinimumWidth(240)
        inspector_layout = QVBoxLayout(inspector_card)
        inspector_layout.setContentsMargins(16, 14, 16, 14)
        inspector_layout.setSpacing(12)

        insp_title = QLabel("Execution State")
        insp_title.setProperty("class", "section_title")
        inspector_layout.addWidget(insp_title)

        cpu_title = QLabel("Active CPU Core")
        cpu_title.setProperty("class", "field_label")
        inspector_layout.addWidget(cpu_title)

        self.cpu_status_label = QLabel("CPU IDLE")
        self.cpu_status_label.setProperty("class", "status_banner")
        self.cpu_status_label.setProperty("status", "")
        self.cpu_status_label.setWordWrap(True)
        inspector_layout.addWidget(self.cpu_status_label)

        div = QFrame()
        div.setProperty("class", "hairline_h")
        inspector_layout.addWidget(div)

        queue_title = QLabel("Ready Queue")
        queue_title.setProperty("class", "field_label")
        inspector_layout.addWidget(queue_title)

        self.ready_queue_label = QLabel("[ Empty ]")
        self.ready_queue_label.setProperty("class", "mono_well")
        self.ready_queue_label.setWordWrap(True)
        inspector_layout.addWidget(self.ready_queue_label)

        inspector_layout.addStretch()
        lower_split.addWidget(inspector_card)
        lower_split.setStretchFactor(0, 64)
        lower_split.setStretchFactor(1, 36)

        layout.addWidget(lower_split, stretch=1)

        scroll_area.setWidget(container)
        outer_layout.addWidget(scroll_area)
        self._sync_theme_icons()

    def _sync_theme_icons(self, *_args: object) -> None:
        t = self._theme_mgr.tokens
        self.run_btn.setIcon(render_icon("play", t["surface"], 14))
        self.btn_reset.setIcon(render_icon("reset", t["text_secondary"], 14))
        self.btn_prev.setIcon(render_icon("step_back", t["text_secondary"], 14))
        self.btn_next.setIcon(render_icon("step_fwd", t["text_secondary"], 14))
        self._update_play_button_appearance()

    def _update_play_button_appearance(self) -> None:
        t = self._theme_mgr.tokens
        if self._timer.isActive():
            self.btn_play.setText("Pause")
            self.btn_play.setIcon(render_icon("pause", t["surface"], 14))
        else:
            self.btn_play.setText("Play")
            self.btn_play.setIcon(render_icon("play", t["surface"], 14))

    def _select_algo_index(self, idx: int) -> None:
        self.algo_combo.setCurrentIndex(idx)
        self.run_scheduling()

    def _on_algo_changed(self) -> None:
        """Toggle time quantum input when Round Robin is selected and sync segmented buttons."""
        current_idx = self.algo_combo.currentIndex()
        for idx, btn in enumerate(self._algo_buttons):
            btn.setProperty("active", "true" if idx == current_idx else "false")
            _polish(btn)

        algo = self.algo_combo.currentData()
        is_rr = algo == SchedulingAlgorithm.ROUND_ROBIN
        self.quantum_label.setVisible(is_rr)
        self.quantum_input.setVisible(is_rr)

    def _open_add_dialog(self) -> None:
        """Open dialog to add a process to the workload."""
        dialog = AddScheduleProcessDialog(next_pid=self._next_pid, parent=self)
        if dialog.exec():
            name, arrival, burst, priority = dialog.get_data()
            proc = Process(
                pid=self._next_pid,
                name=name,
                arrival_time=arrival,
                priority=priority,
                burst_time=burst,
            )
            self._next_pid += 1
            self._workload.append(proc)
            self._update_workload_ui()

    def load_sample_workload(self) -> None:
        """Load canonical Silberschatz 4-process sample workload."""
        self._workload.clear()
        for i, (name, arr, burst, prio) in enumerate(self.SAMPLE_WORKLOAD, start=1):
            proc = Process(pid=i, name=name, arrival_time=arr, burst_time=burst, priority=prio)
            self._workload.append(proc)
        self._next_pid = len(self._workload) + 1
        self._update_workload_ui()
        self.run_scheduling()

    def import_from_process_manager(self) -> None:
        """Import processes from the active ProcessManager."""
        if not self.process_manager:
            QMessageBox.information(self, "Import Workload", "Process Manager is not active.")
            return

        all_procs = self.process_manager.get_all_processes()
        if not all_procs:
            QMessageBox.information(
                self,
                "Import Workload",
                "No processes found in Process Manager. Spawn processes in the Process Management tab first."
            )
            return

        self._workload.clear()
        for p in all_procs:
            cloned = Process(
                pid=p.pid,
                name=p.name,
                arrival_time=p.arrival_time,
                burst_time=p.burst_time,
                priority=p.priority,
            )
            self._workload.append(cloned)

        self._next_pid = max(p.pid for p in self._workload) + 1
        self._update_workload_ui()
        self.run_scheduling()

    def clear_workload(self) -> None:
        """Clear all processes from the scheduling workload."""
        self._workload.clear()
        self._next_pid = 1
        self._update_workload_ui()
        self.run_scheduling()

    def _update_workload_ui(self) -> None:
        count = len(self._workload)
        self.workload_count_label.setText(f"{count} process{'es' if count != 1 else ''} in workload")

    def run_scheduling(self) -> None:
        """Execute the selected CPU scheduling algorithm on the current workload."""
        self._timer.stop()
        self._update_play_button_appearance()

        if not self._workload:
            self._last_result = None
            self.gantt_chart.set_data([], 0)
            self.results_table.setRowCount(0)
            self._update_metrics_cards(None)
            self.time_display_label.setText("Simulation Time: t = 0 / 0 ticks")
            self.cpu_status_label.setText("CPU IDLE")
            self.cpu_status_label.setProperty("status", "")
            _polish(self.cpu_status_label)
            self.ready_queue_label.setText("[ Empty ]")
            return

        algo = self.algo_combo.currentData()
        q = self.quantum_input.value()

        workload_copy = [
            Process(
                pid=p.pid,
                name=p.name,
                arrival_time=p.arrival_time,
                burst_time=p.burst_time,
                priority=p.priority
            )
            for p in self._workload
        ]

        result = self.scheduler.schedule(algo, workload_copy, time_quantum=q)
        self._last_result = result

        self.gantt_chart.set_data(result.gantt_chart, result.total_time, current_tick=0)
        self._update_results_table(result.process_metrics)
        self._update_metrics_cards(result)

        state0 = self.scheduler.get_step_at(0)
        self._render_step_state(state0)

    def _update_results_table(self, metrics: List[ProcessMetrics]) -> None:
        """Populate the performance metrics table."""
        self.results_table.setRowCount(len(metrics))
        for row, m in enumerate(metrics):
            self.results_table.setItem(row, 0, QTableWidgetItem(f"P{m.pid}"))
            self.results_table.setItem(row, 1, QTableWidgetItem(m.name))
            self.results_table.setItem(row, 2, QTableWidgetItem(f"{m.arrival_time}"))
            self.results_table.setItem(row, 3, QTableWidgetItem(f"{m.burst_time}"))
            self.results_table.setItem(row, 4, QTableWidgetItem(f"{m.completion_time}"))
            self.results_table.setItem(row, 5, QTableWidgetItem(f"{m.turnaround_time}"))
            self.results_table.setItem(row, 6, QTableWidgetItem(f"{m.waiting_time}"))
            self.results_table.setItem(row, 7, QTableWidgetItem(f"{m.response_time}"))

            for col in range(8):
                item = self.results_table.item(row, col)
                if item:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
                        if col == 1
                        else Qt.AlignmentFlag.AlignCenter
                    )

    def _update_metrics_cards(self, result: Optional[SchedulingResult]) -> None:
        """Update the 5 summary cards with algorithm performance results."""
        if result is None:
            self.card_avg_wait.set_value("0.0 ms")
            self.card_avg_ta.set_value("0.0 ms")
            self.card_avg_resp.set_value("0.0 ms")
            self.card_util.set_value("0.0%")
            self.card_throughput.set_value("0.00")
            return

        self.card_avg_wait.set_value(f"{result.avg_waiting_time} ticks")
        self.card_avg_ta.set_value(f"{result.avg_turnaround_time} ticks")
        self.card_avg_resp.set_value(f"{result.avg_response_time} ticks")
        self.card_util.set_value(f"{result.cpu_utilization_percent}%")
        self.card_throughput.set_value(f"{result.throughput:.3f}")

    def _render_step_state(self, state: Optional[ScheduleStepState]) -> None:
        """Update live CPU core status and ready queue display for a given tick."""
        if state is None or self._last_result is None:
            self.time_display_label.setText("Simulation Time: t = 0 / 0 ticks")
            self.cpu_status_label.setText("CPU IDLE")
            self.cpu_status_label.setProperty("status", "")
            _polish(self.cpu_status_label)
            self.ready_queue_label.setText("[ Empty ]")
            self.gantt_chart.set_playhead(None)
            return

        t = state.current_time
        tot = self._last_result.total_time
        self.time_display_label.setText(f"Simulation Time: t = {t} / {tot} ticks")
        self.gantt_chart.set_playhead(t)

        if state.is_idle:
            self.cpu_status_label.setText("IDLE")
            self.cpu_status_label.setProperty("status", "")
        else:
            self.cpu_status_label.setText(f"ACTIVE: P{state.running_process_pid} ({state.running_process_name})")
            self.cpu_status_label.setProperty("status", "safe")
        _polish(self.cpu_status_label)

        if state.ready_queue_pids:
            q_str = " -> ".join(f"P{pid}" for pid in state.ready_queue_pids)
            self.ready_queue_label.setText(f"[ {q_str} ]")
        else:
            self.ready_queue_label.setText("[ Empty ]")

    def next_step(self) -> None:
        """Advance simulation by 1 tick."""
        state = self.scheduler.next_step()
        self._render_step_state(state)

    def previous_step(self) -> None:
        """Rewind simulation by 1 tick."""
        state = self.scheduler.previous_step()
        self._render_step_state(state)

    def reset_simulation(self) -> None:
        """Reset playback to tick 0."""
        self._timer.stop()
        self._update_play_button_appearance()
        state0 = self.scheduler.reset_simulation()
        self._render_step_state(state0)

    def toggle_play(self) -> None:
        """Toggle automatic timeline playback."""
        if self._timer.isActive():
            self._timer.stop()
        else:
            if self._last_result and self.scheduler.timeline.current_tick >= self._last_result.total_time:
                self.reset_simulation()
            self._timer.start(self._tick_interval_ms)
        self._update_play_button_appearance()

    def _on_timer_tick(self) -> None:
        if not self._last_result:
            self._timer.stop()
            self._update_play_button_appearance()
            return

        if self.scheduler.timeline.current_tick >= self._last_result.total_time:
            self._timer.stop()
            self._update_play_button_appearance()
            return

        self.next_step()

    def _on_speed_changed(self, val: int) -> None:
        self._tick_interval_ms = val
        self.speed_val_label.setText(f"{val} ms")
        if self._timer.isActive():
            self._timer.setInterval(val)

    def refresh(self) -> None:
        """Refreshes page state when navigated to."""
        pass
