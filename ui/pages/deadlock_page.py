"""Deadlock Avoidance (Banker's Algorithm) page for PRIME OS."""

from typing import List, Optional
from core.deadlock.models import (
    ResourceConfig,
    SafetyResult,
    RequestResult,
    ReleaseResult,
)
from core.deadlock.resource_manager import ResourceManager, ResourceManagerError
from ui.components.stat_card import StatCard
from ui.components.telemetry_strip import TelemetryStrip
from ui.components.smooth_table import SmoothTableWidget
from ui.components.icons import render_icon
from ui.themes.theme_manager import ThemeManager, get_mono_font
from ui.qt_compat import (
    Qt, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QTableWidgetItem, QHeaderView, QScrollArea, QSplitter, QSizePolicy,
    QSpinBox, QComboBox, QLineEdit, QMessageBox, QSize
)


def _polish(widget: QWidget) -> None:
    if hasattr(widget, "style") and widget.style() is not None:
        widget.style().unpolish(widget)
        widget.style().polish(widget)


class DeadlockPage(QWidget):
    """Deadlock Avoidance Page featuring Banker's Algorithm (Matrix Workbench)."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.rm = ResourceManager()
        self._updating_tables = False
        self._theme_mgr = ThemeManager.get_instance()
        self._setup_ui()
        self._theme_mgr.theme_changed.connect(self._sync_theme_icons)
        self._load_standard_example()

    def _setup_ui(self) -> None:
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame if hasattr(QFrame, "Shape") else 0)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        content = QWidget()
        content.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        self.content_layout = QVBoxLayout(content)
        self.content_layout.setContentsMargins(20, 18, 20, 20)
        self.content_layout.setSpacing(14)

        self._build_stat_cards()
        self._build_config_card()
        self._build_matrices_section()
        self._build_lower_workbench()

        self.scroll_area.setWidget(content)
        outer_layout.addWidget(self.scroll_area)
        self._sync_theme_icons()

    def _build_stat_cards(self) -> None:
        self.card_status = StatCard(title="System State", value="SAFE", subtitle="Pending check")
        self.card_processes = StatCard(title="Processes", value="5", subtitle="P0 — P4")
        self.card_resources = StatCard(title="Resources", value="3 Types", subtitle="Total: 10, 5, 7")
        self.card_last_op = StatCard(title="Last Action", value="Ready", subtitle="Awaiting request")

        strip = TelemetryStrip([
            self.card_status,
            self.card_processes,
            self.card_resources,
            self.card_last_op,
        ])
        self.content_layout.addWidget(strip)

    def _build_config_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "content_card")
        layout = QHBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        lbl_p = QLabel("Processes")
        lbl_p.setProperty("class", "field_label")
        layout.addWidget(lbl_p)
        self.spin_processes = QSpinBox()
        self.spin_processes.setRange(1, 10)
        self.spin_processes.setValue(5)
        self.spin_processes.setFixedWidth(56)
        layout.addWidget(self.spin_processes)

        lbl_r = QLabel("Resources")
        lbl_r.setProperty("class", "field_label")
        layout.addWidget(lbl_r)
        self.spin_resources = QSpinBox()
        self.spin_resources.setRange(1, 6)
        self.spin_resources.setValue(3)
        self.spin_resources.setFixedWidth(56)
        layout.addWidget(self.spin_resources)

        lbl_t = QLabel("Total Pool")
        lbl_t.setProperty("class", "field_label")
        layout.addWidget(lbl_t)
        self.edit_totals = QLineEdit("10, 5, 7")
        self.edit_totals.setPlaceholderText("e.g. 10, 5, 7")
        self.edit_totals.setFont(get_mono_font(11))
        self.edit_totals.setMinimumWidth(110)
        layout.addWidget(self.edit_totals, stretch=1)

        btn_apply = QPushButton("Apply Config")
        btn_apply.setProperty("class", "btn_primary")
        btn_apply.clicked.connect(self._apply_custom_config)
        layout.addWidget(btn_apply)

        btn_load_standard = QPushButton("Standard Example")
        btn_load_standard.setProperty("class", "btn_secondary")
        btn_load_standard.clicked.connect(self._load_standard_example)
        layout.addWidget(btn_load_standard)

        self.btn_reset = QPushButton("Reset")
        self.btn_reset.setProperty("class", "btn_ghost")
        self.btn_reset.setIconSize(QSize(14, 14))
        self.btn_reset.clicked.connect(self._reset_matrices)
        layout.addWidget(self.btn_reset)

        self.content_layout.addWidget(card)

    def _build_matrices_section(self) -> None:
        matrices_card = QFrame()
        matrices_card.setProperty("class", "content_card")
        layout = QVBoxLayout(matrices_card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        top_row = QHBoxLayout()
        top_row.setSpacing(10)

        title = QLabel("Resource Allocation Matrices")
        title.setProperty("class", "section_title")
        top_row.addWidget(title)

        desc = QLabel("Editable Allocation and Maximum claims; Need is auto-derived.")
        desc.setProperty("class", "muted_text")
        top_row.addWidget(desc)
        top_row.addStretch()

        self.label_available = QLabel("Available: [ A: 3, B: 3, C: 2 ]")
        self.label_available.setProperty("class", "status_banner")
        self.label_available.setProperty("status", "safe")
        self.label_available.setFont(get_mono_font(11, bold=True))
        top_row.addWidget(self.label_available)

        btn_recalc = QPushButton("Update Need & Available")
        btn_recalc.setProperty("class", "btn_secondary")
        btn_recalc.clicked.connect(self._on_table_edit_sync)
        top_row.addWidget(btn_recalc)

        layout.addLayout(top_row)

        tables_row = QHBoxLayout()
        tables_row.setSpacing(14)

        alloc_col = QVBoxLayout()
        alloc_col.setSpacing(6)
        alloc_label = QLabel("Allocation Matrix")
        alloc_label.setProperty("class", "field_label")
        alloc_col.addWidget(alloc_label)
        self.table_alloc = SmoothTableWidget(5, 3)
        self.table_alloc.setFont(get_mono_font(11))
        self.table_alloc.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_alloc.verticalHeader().setDefaultSectionSize(28)
        self.table_alloc.setMinimumHeight(175)
        self.table_alloc.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        self.table_alloc.cellChanged.connect(self._on_cell_changed)
        alloc_col.addWidget(self.table_alloc)
        tables_row.addLayout(alloc_col, stretch=1)

        max_col = QVBoxLayout()
        max_col.setSpacing(6)
        max_label = QLabel("Maximum Claim")
        max_label.setProperty("class", "field_label")
        max_col.addWidget(max_label)
        self.table_max = SmoothTableWidget(5, 3)
        self.table_max.setFont(get_mono_font(11))
        self.table_max.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_max.verticalHeader().setDefaultSectionSize(28)
        self.table_max.setMinimumHeight(175)
        self.table_max.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        self.table_max.cellChanged.connect(self._on_cell_changed)
        max_col.addWidget(self.table_max)
        tables_row.addLayout(max_col, stretch=1)

        need_col = QVBoxLayout()
        need_col.setSpacing(6)
        need_label = QLabel("Need (Max - Alloc)")
        need_label.setProperty("class", "field_label")
        need_col.addWidget(need_label)
        self.table_need = SmoothTableWidget(5, 3)
        self.table_need.setFont(get_mono_font(11))
        self.table_need.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_need.verticalHeader().setDefaultSectionSize(28)
        self.table_need.setMinimumHeight(175)
        self.table_need.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        need_col.addWidget(self.table_need)
        tables_row.addLayout(need_col, stretch=1)

        layout.addLayout(tables_row)
        self.content_layout.addWidget(matrices_card)

    def _build_lower_workbench(self) -> None:
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        # Left (58%): Safety Algorithm Verification
        safety_card = QFrame()
        safety_card.setProperty("class", "content_card")
        safety_card.setMinimumWidth(380)
        s_layout = QVBoxLayout(safety_card)
        s_layout.setContentsMargins(16, 14, 16, 14)
        s_layout.setSpacing(10)

        top_row = QHBoxLayout()
        s_title = QLabel("Safety Sequence Verification")
        s_title.setProperty("class", "section_title")
        top_row.addWidget(s_title)
        top_row.addStretch()

        self.btn_run_safety = QPushButton("Check Safety State")
        self.btn_run_safety.setProperty("class", "btn_primary")
        self.btn_run_safety.setIconSize(QSize(14, 14))
        self.btn_run_safety.clicked.connect(self._run_safety_check)
        top_row.addWidget(self.btn_run_safety)

        self.badge_safety = QLabel("STATUS: SAFE")
        self.badge_safety.setProperty("class", "status_banner")
        self.badge_safety.setProperty("status", "safe")
        self.badge_safety.setFont(get_mono_font(11, bold=True))
        top_row.addWidget(self.badge_safety)
        s_layout.addLayout(top_row)

        self.label_sequence = QLabel("Safe Sequence: P1 -> P3 -> P4 -> P0 -> P2")
        self.label_sequence.setProperty("class", "mono_well")
        self.label_sequence.setWordWrap(True)
        s_layout.addWidget(self.label_sequence)

        self.label_safety_explanation = QLabel(
            "Work initializes to Available; each process with Need <= Work runs to completion and releases Allocation."
        )
        self.label_safety_explanation.setProperty("class", "muted_text")
        self.label_safety_explanation.setWordWrap(True)
        s_layout.addWidget(self.label_safety_explanation)

        self.table_safety_steps = SmoothTableWidget(0, 7)
        self.table_safety_steps.setHorizontalHeaderLabels([
            "Step", "Proc", "Work Before", "Need Checked", "Alloc Added", "Work After", "Explanation"
        ])
        for c in range(6):
            self.table_safety_steps.horizontalHeader().setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
        self.table_safety_steps.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        self.table_safety_steps.verticalHeader().setVisible(False)
        self.table_safety_steps.setMinimumHeight(200)
        self.table_safety_steps.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        s_layout.addWidget(self.table_safety_steps)

        splitter.addWidget(safety_card)

        # Right (42%): Stacked Request Evaluator & Release Panel
        ops_container = QWidget()
        ops_container.setMinimumWidth(260)
        ops_layout = QVBoxLayout(ops_container)
        ops_layout.setContentsMargins(0, 0, 0, 0)
        ops_layout.setSpacing(14)

        # Request Card
        req_card = QFrame()
        req_card.setProperty("class", "content_card")
        req_layout = QVBoxLayout(req_card)
        req_layout.setContentsMargins(16, 14, 16, 14)
        req_layout.setSpacing(8)

        req_title = QLabel("Evaluate Resource Request")
        req_title.setProperty("class", "section_title")
        req_layout.addWidget(req_title)

        req_desc = QLabel(
            "Tests Request <= Need, Request <= Available, and speculative Safety with rollback on unsafe states."
        )
        req_desc.setProperty("class", "muted_text")
        req_desc.setWordWrap(True)
        req_layout.addWidget(req_desc)

        req_form = QHBoxLayout()
        req_form.setSpacing(8)
        self.combo_req_proc = QComboBox()
        req_form.addWidget(self.combo_req_proc)

        self.edit_req_vector = QLineEdit("1, 0, 2")
        self.edit_req_vector.setPlaceholderText("e.g. 1, 0, 2")
        self.edit_req_vector.setFont(get_mono_font(11))
        req_form.addWidget(self.edit_req_vector, stretch=1)

        btn_req = QPushButton("Submit Request")
        btn_req.setProperty("class", "btn_primary")
        btn_req.clicked.connect(self._submit_request)
        req_form.addWidget(btn_req)
        req_layout.addLayout(req_form)

        self.label_req_result = QLabel("No request submitted yet.")
        self.label_req_result.setProperty("class", "status_banner")
        self.label_req_result.setProperty("status", "")
        self.label_req_result.setWordWrap(True)
        req_layout.addWidget(self.label_req_result)
        ops_layout.addWidget(req_card)

        # Release Card
        rel_card = QFrame()
        rel_card.setProperty("class", "content_card")
        rel_layout = QVBoxLayout(rel_card)
        rel_layout.setContentsMargins(16, 14, 16, 14)
        rel_layout.setSpacing(8)

        rel_title = QLabel("Release Allocated Resources")
        rel_title.setProperty("class", "section_title")
        rel_layout.addWidget(rel_title)

        rel_desc = QLabel("Return held resource instances from a process back to the Available pool.")
        rel_desc.setProperty("class", "muted_text")
        rel_desc.setWordWrap(True)
        rel_layout.addWidget(rel_desc)

        rel_form = QHBoxLayout()
        rel_form.setSpacing(8)
        self.combo_rel_proc = QComboBox()
        rel_form.addWidget(self.combo_rel_proc)

        self.edit_rel_vector = QLineEdit("1, 0, 0")
        self.edit_rel_vector.setPlaceholderText("e.g. 1, 0, 0")
        self.edit_rel_vector.setFont(get_mono_font(11))
        rel_form.addWidget(self.edit_rel_vector, stretch=1)

        btn_rel = QPushButton("Release")
        btn_rel.setProperty("class", "btn_secondary")
        btn_rel.clicked.connect(self._submit_release)
        rel_form.addWidget(btn_rel)
        rel_layout.addLayout(rel_form)

        self.label_rel_result = QLabel("No resource release submitted yet.")
        self.label_rel_result.setProperty("class", "status_banner")
        self.label_rel_result.setProperty("status", "")
        self.label_rel_result.setWordWrap(True)
        rel_layout.addWidget(self.label_rel_result)
        ops_layout.addWidget(rel_card)
        ops_layout.addStretch()

        splitter.addWidget(ops_container)
        splitter.setStretchFactor(0, 58)
        splitter.setStretchFactor(1, 42)
        self.content_layout.addWidget(splitter, stretch=1)

    def _sync_theme_icons(self, *_args: object) -> None:
        t = self._theme_mgr.tokens
        self.btn_run_safety.setIcon(render_icon("check", t["surface"], 14))
        self.btn_reset.setIcon(render_icon("reset", t["text_secondary"], 14))

    def _load_standard_example(self) -> None:
        """Load textbook standard example (5 processes, 3 resources)."""
        self.rm.load_standard_example()
        state = self.rm.state

        self.spin_processes.setValue(state.num_processes)
        self.spin_resources.setValue(state.num_resources)
        self.edit_totals.setText(", ".join(str(x) for x in state.total))

        self._refresh_all_tables()
        self._run_safety_check()

        self.card_last_op.set_value("Example Loaded")
        self.card_last_op.set_subtitle("5P / 3R textbook")

    def _apply_custom_config(self) -> None:
        """Apply custom configuration from controls."""
        n_p = self.spin_processes.value()
        n_r = self.spin_resources.value()

        raw_totals = self.edit_totals.text()
        try:
            totals = [int(x.strip()) for x in raw_totals.split(",") if x.strip()]
            if len(totals) != n_r:
                QMessageBox.warning(
                    self, "Configuration Error",
                    f"Total instances count ({len(totals)}) does not match resource types count ({n_r})."
                )
                return
        except ValueError:
            QMessageBox.warning(self, "Configuration Error", "Totals must be integer numbers separated by commas.")
            return

        p_names = [f"P{i}" for i in range(n_p)]
        r_names = [chr(ord('A') + j) for j in range(n_r)]
        alloc = [[0] * n_r for _ in range(n_p)]
        max_m = [[totals[j] for j in range(n_r)] for _ in range(n_p)]

        config = ResourceConfig(
            process_names=p_names,
            resource_names=r_names,
            total=totals,
            allocation=alloc,
            maximum=max_m,
        )

        try:
            self.rm.configure(config)
        except ResourceManagerError as e:
            QMessageBox.warning(self, "Configuration Error", str(e))
            return

        self._refresh_all_tables()
        self._run_safety_check()

        self.card_last_op.set_value("Config Applied")
        self.card_last_op.set_subtitle(f"{n_p} Procs, {n_r} Res")

    def _reset_matrices(self) -> None:
        """Reset allocations to 0 and maximums to total."""
        if not self.rm.is_configured:
            return
        state = self.rm.state
        n = state.num_processes
        m = state.num_resources
        config = ResourceConfig(
            process_names=list(state.process_names),
            resource_names=list(state.resource_names),
            total=list(state.total),
            allocation=[[0] * m for _ in range(n)],
            maximum=[list(state.total) for _ in range(n)],
        )
        self.rm.configure(config)
        self._refresh_all_tables()
        self._run_safety_check()
        self.card_last_op.set_value("Reset All")
        self.card_last_op.set_subtitle("Allocation set to 0")

    def _on_cell_changed(self, row: int, column: int) -> None:
        if self._updating_tables or not self.rm.is_configured:
            return
        self._sync_matrices_from_tables(silent=True)

    def _on_table_edit_sync(self) -> None:
        self._sync_matrices_from_tables(silent=False)

    def _sync_matrices_from_tables(self, silent: bool = False) -> bool:
        if not self.rm.is_configured:
            return False

        state = self.rm.state
        n = state.num_processes
        m = state.num_resources

        alloc: List[List[int]] = []
        max_m: List[List[int]] = []

        try:
            for i in range(n):
                alloc_row = []
                for j in range(m):
                    item = self.table_alloc.item(i, j)
                    val = int(item.text().strip()) if item and item.text().strip() else 0
                    alloc_row.append(val)
                alloc.append(alloc_row)

            for i in range(n):
                max_row = []
                for j in range(m):
                    item = self.table_max.item(i, j)
                    val = int(item.text().strip()) if item and item.text().strip() else 0
                    max_row.append(val)
                max_m.append(max_row)

            config = ResourceConfig(
                process_names=list(state.process_names),
                resource_names=list(state.resource_names),
                total=list(state.total),
                allocation=alloc,
                maximum=max_m,
            )
            self.rm.configure(config)
        except (ValueError, ResourceManagerError) as e:
            if not silent:
                QMessageBox.warning(self, "Invalid Matrix Data", str(e))
            return False

        self._refresh_need_and_available()
        return True

    def _refresh_all_tables(self) -> None:
        if not self.rm.is_configured:
            return

        self._updating_tables = True
        state = self.rm.state
        n = state.num_processes
        m = state.num_resources

        self.combo_req_proc.clear()
        self.combo_rel_proc.clear()
        for p in state.process_names:
            self.combo_req_proc.addItem(p)
            self.combo_rel_proc.addItem(p)

        self.card_processes.set_value(f"{n}")
        self.card_processes.set_subtitle(", ".join(state.process_names))
        self.card_resources.set_value(f"{m} Types")
        self.card_resources.set_subtitle(f"Total: {', '.join(str(x) for x in state.total)}")

        headers = list(state.resource_names)
        for table in (self.table_alloc, self.table_max, self.table_need):
            table.setRowCount(n)
            table.setColumnCount(m)
            table.setHorizontalHeaderLabels(headers)
            table.setVerticalHeaderLabels(state.process_names)

        for i in range(n):
            for j in range(m):
                item_a = QTableWidgetItem(str(state.allocation[i][j]))
                item_a.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table_alloc.setItem(i, j, item_a)

                item_m = QTableWidgetItem(str(state.maximum[i][j]))
                item_m.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table_max.setItem(i, j, item_m)

                item_n = QTableWidgetItem(str(state.need[i][j]))
                item_n.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if hasattr(Qt, "ItemFlag"):
                    item_n.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                self.table_need.setItem(i, j, item_n)

        avail_str = ", ".join(f"{state.resource_names[j]}: {state.available[j]}" for j in range(m))
        self.label_available.setText(f"Available: [ {avail_str} ]")

        self._updating_tables = False

    def _refresh_need_and_available(self) -> None:
        if not self.rm.is_configured:
            return

        self._updating_tables = True
        state = self.rm.state
        n = state.num_processes
        m = state.num_resources

        for i in range(n):
            for j in range(m):
                item_n = QTableWidgetItem(str(state.need[i][j]))
                item_n.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if hasattr(Qt, "ItemFlag"):
                    item_n.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                self.table_need.setItem(i, j, item_n)

        avail_str = ", ".join(f"{state.resource_names[j]}: {state.available[j]}" for j in range(m))
        self.label_available.setText(f"Available: [ {avail_str} ]")

        self._updating_tables = False

    def _run_safety_check(self) -> None:
        if not self.rm.is_configured:
            return

        self._sync_matrices_from_tables(silent=True)
        res: SafetyResult = self.rm.check_safety()

        if res.is_safe:
            self.badge_safety.setText("STATUS: SAFE")
            self.badge_safety.setProperty("status", "safe")
            seq_str = " -> ".join(res.safe_sequence)
            self.label_sequence.setText(f"Safe Sequence: {seq_str}")
            self.card_status.set_value("SAFE")
            self.card_status.set_subtitle(f"Seq: {seq_str}")
        else:
            self.badge_safety.setText("STATUS: DEADLOCK / UNSAFE")
            self.badge_safety.setProperty("status", "unsafe")
            blocked_str = ", ".join(res.unfinished_processes)
            self.label_sequence.setText(f"No complete safe sequence. Blocked: {blocked_str}")
            self.card_status.set_value("UNSAFE")
            self.card_status.set_subtitle(f"Blocked: {blocked_str}")

        _polish(self.badge_safety)
        self.label_safety_explanation.setText(res.explanation)

        self.table_safety_steps.setRowCount(len(res.steps))
        for r, step in enumerate(res.steps):
            col_data = [
                str(step.step_number),
                step.process_name if step.process_name else "—",
                str(step.work_before),
                str(step.need_checked) if step.need_checked else "—",
                str(step.allocation_added) if step.allocation_added else "—",
                str(step.work_after),
                step.explanation
            ]
            for c, text in enumerate(col_data):
                item = QTableWidgetItem(text)
                if c < 6:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table_safety_steps.setItem(r, c, item)

    def _submit_request(self) -> None:
        if not self.rm.is_configured:
            return

        self._sync_matrices_from_tables(silent=True)
        state = self.rm.state
        p_name = self.combo_req_proc.currentText()
        if not p_name:
            return

        raw_vec = self.edit_req_vector.text()
        try:
            req_vec = [int(x.strip()) for x in raw_vec.split(",") if x.strip()]
            if len(req_vec) != state.num_resources:
                self.label_req_result.setText(
                    f"Error: Request has {len(req_vec)} components, expected {state.num_resources}."
                )
                self.label_req_result.setProperty("status", "error")
                _polish(self.label_req_result)
                return
        except ValueError:
            self.label_req_result.setText("Error: Enter integer resource numbers separated by commas.")
            self.label_req_result.setProperty("status", "error")
            _polish(self.label_req_result)
            return

        result: RequestResult = self.rm.request_resources(p_name, req_vec)

        if result.approved:
            seq_str = " -> ".join(result.resulting_safe_sequence)
            self.label_req_result.setText(
                f"APPROVED: {result.reason} Safe sequence: {seq_str}"
            )
            self.label_req_result.setProperty("status", "safe")
            _polish(self.label_req_result)
            self.card_last_op.set_value(f"Req {p_name} Granted")
            self.card_last_op.set_subtitle(f"{req_vec} allocated")
            self._refresh_all_tables()
            self._run_safety_check()
        else:
            self.label_req_result.setText(f"DENIED: {result.reason}")
            self.label_req_result.setProperty("status", "denied")
            _polish(self.label_req_result)
            self.card_last_op.set_value(f"Req {p_name} Denied")
            self.card_last_op.set_subtitle("State preserved")

    def _submit_release(self) -> None:
        if not self.rm.is_configured:
            return

        self._sync_matrices_from_tables(silent=True)
        state = self.rm.state
        p_name = self.combo_rel_proc.currentText()
        if not p_name:
            return

        raw_vec = self.edit_rel_vector.text()
        try:
            rel_vec = [int(x.strip()) for x in raw_vec.split(",") if x.strip()]
            if len(rel_vec) != state.num_resources:
                self.label_rel_result.setText(
                    f"Error: Release has {len(rel_vec)} components, expected {state.num_resources}."
                )
                self.label_rel_result.setProperty("status", "error")
                _polish(self.label_rel_result)
                return
        except ValueError:
            self.label_rel_result.setText("Error: Enter integer resource numbers separated by commas.")
            self.label_rel_result.setProperty("status", "error")
            _polish(self.label_rel_result)
            return

        result: ReleaseResult = self.rm.release_resources(p_name, rel_vec)

        if result.success:
            self.label_rel_result.setText(f"RELEASED: {result.reason}")
            self.label_rel_result.setProperty("status", "safe")
            _polish(self.label_rel_result)
            self.card_last_op.set_value(f"Rel {p_name} OK")
            self.card_last_op.set_subtitle(f"{rel_vec} released")
            self._refresh_all_tables()
            self._run_safety_check()
        else:
            self.label_rel_result.setText(f"FAILED: {result.reason}")
            self.label_rel_result.setProperty("status", "error")
            _polish(self.label_rel_result)
            self.card_last_op.set_value(f"Rel {p_name} Failed")
            self.card_last_op.set_subtitle(result.reason)
