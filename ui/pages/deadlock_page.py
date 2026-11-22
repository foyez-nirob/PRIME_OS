"""Deadlock Avoidance (Banker's Algorithm) page for PRIME OS."""

from typing import List, Optional, Dict, Any
from core.deadlock.models import (
    ResourceConfig,
    BankersState,
    SafetyResult,
    SafetyStep,
    RequestResult,
    ReleaseResult,
)
from core.deadlock.resource_manager import ResourceManager, ResourceManagerError
from ui.components.stat_card import StatCard
from ui.components.smooth_table import SmoothTableWidget
from ui.qt_compat import (
    Qt, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton, QFrame,
    QTableWidgetItem, QScrollArea, QSizePolicy, QSpinBox, QComboBox, QLineEdit,
    QMessageBox
)


class DeadlockPage(QWidget):
    """Deadlock Avoidance Page featuring Banker's Algorithm.

    Provides:
    - Resource environment configuration (processes, resource types, totals)
    - Side-by-side matrices: Allocation, Maximum, Need (auto-computed), Available
    - Standard Silberschatz textbook demonstration loader
    - Safety algorithm execution with full step-by-step trace table
    - Resource request evaluation with temporary state testing and rollback
    - Resource release evaluation and state update
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.rm = ResourceManager()
        self._updating_tables = False
        self._setup_ui()
        # Load standard example by default so page is immediately active
        self._load_standard_example()

    # ------------------------------------------------------------------
    # UI Setup
    # ------------------------------------------------------------------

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
        self.content_layout.setContentsMargins(20, 16, 20, 24)
        self.content_layout.setSpacing(16)

        self._build_header()
        self._build_stat_cards()
        self._build_config_card()
        self._build_matrices_section()
        self._build_safety_section()
        self._build_request_and_release_section()

        self.scroll_area.setWidget(content)
        outer_layout.addWidget(self.scroll_area)

    def _build_header(self) -> None:
        header_frame = QFrame()
        header_frame.setProperty("class", "card")
        header_layout = QVBoxLayout(header_frame)
        header_layout.setContentsMargins(16, 14, 16, 14)
        header_layout.setSpacing(4)

        title = QLabel("Deadlock Avoidance — Banker's Algorithm")
        title.setStyleSheet("font-size: 18px; font-weight: 700; color: #0F172A;")
        desc = QLabel(
            "Simulate Dijkstra's Banker's Algorithm for deadlock avoidance in multi-resource systems. "
            "Track Allocation, Maximum, and Need matrices, verify system safety, and evaluate dynamic resource requests with rollback."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size: 13px; color: #475569;")

        header_layout.addWidget(title)
        header_layout.addWidget(desc)
        self.content_layout.addWidget(header_frame)

    def _build_stat_cards(self) -> None:
        cards_grid = QHBoxLayout()
        cards_grid.setSpacing(12)

        self.card_status = StatCard(
            title="SYSTEM STATE",
            value="SAFE",
            subtitle="Initial evaluation",
            tag="Verified"
        )
        self.card_processes = StatCard(
            title="PROCESSES",
            value="5",
            subtitle="P0 — P4",
            tag="Active"
        )
        self.card_resources = StatCard(
            title="RESOURCES",
            value="3 Types",
            subtitle="A, B, C instances",
            tag="Total: 10, 5, 7"
        )
        self.card_last_op = StatCard(
            title="LAST OPERATION",
            value="Ready",
            subtitle="Awaiting user action",
            tag="Status"
        )

        cards_grid.addWidget(self.card_status)
        cards_grid.addWidget(self.card_processes)
        cards_grid.addWidget(self.card_resources)
        cards_grid.addWidget(self.card_last_op)
        self.content_layout.addLayout(cards_grid)

    def _build_config_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        title = QLabel("Resource Environment Configuration")
        title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        layout.addWidget(title)

        controls_row = QHBoxLayout()
        controls_row.setSpacing(14)

        # Process Count
        controls_row.addWidget(QLabel("Processes:"))
        self.spin_processes = QSpinBox()
        self.spin_processes.setRange(1, 10)
        self.spin_processes.setValue(5)
        controls_row.addWidget(self.spin_processes)

        # Resource Types
        controls_row.addWidget(QLabel("Resource Types:"))
        self.spin_resources = QSpinBox()
        self.spin_resources.setRange(1, 6)
        self.spin_resources.setValue(3)
        controls_row.addWidget(self.spin_resources)

        # Total instances line edit
        controls_row.addWidget(QLabel("Total Instances (comma-separated):"))
        self.edit_totals = QLineEdit("10, 5, 7")
        self.edit_totals.setPlaceholderText("e.g. 10, 5, 7")
        controls_row.addWidget(self.edit_totals)

        # Buttons
        btn_apply = QPushButton("Apply Configuration")
        btn_apply.setStyleSheet(
            "background-color: #4F46E5; color: white; padding: 6px 14px; font-weight: 600; border-radius: 6px;"
        )
        btn_apply.clicked.connect(self._apply_custom_config)
        controls_row.addWidget(btn_apply)

        btn_load_standard = QPushButton("Load Standard Example")
        btn_load_standard.setStyleSheet(
            "background-color: #0EA5E9; color: white; padding: 6px 14px; font-weight: 600; border-radius: 6px;"
        )
        btn_load_standard.clicked.connect(self._load_standard_example)
        controls_row.addWidget(btn_load_standard)

        btn_reset = QPushButton("Reset All")
        btn_reset.setStyleSheet(
            "background-color: #EF4444; color: white; padding: 6px 12px; font-weight: 600; border-radius: 6px;"
        )
        btn_reset.clicked.connect(self._reset_matrices)
        controls_row.addWidget(btn_reset)

        layout.addLayout(controls_row)
        self.content_layout.addWidget(card)

    def _build_matrices_section(self) -> None:
        matrices_card = QFrame()
        matrices_card.setProperty("class", "card")
        layout = QVBoxLayout(matrices_card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        # Top row: title & Available Vector banner
        top_row = QHBoxLayout()
        title = QLabel("System Resource Matrices & Available Vector")
        title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        top_row.addWidget(title)
        top_row.addStretch()

        self.label_available = QLabel("Available: [ A: 3, B: 3, C: 2 ]")
        self.label_available.setStyleSheet(
            "background-color: #ECFDF5; color: #065F46; border: 1px solid #A7F3D0; "
            "padding: 6px 14px; border-radius: 6px; font-weight: 700; font-size: 13px;"
        )
        top_row.addWidget(self.label_available)

        btn_recalc = QPushButton("Update Need & Available")
        btn_recalc.setStyleSheet(
            "background-color: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; "
            "padding: 6px 12px; font-weight: 600; border-radius: 6px;"
        )
        btn_recalc.clicked.connect(self._on_table_edit_sync)
        top_row.addWidget(btn_recalc)

        layout.addLayout(top_row)

        desc = QLabel(
            "Allocation and Maximum tables are editable. Enter values and click 'Update Need & Available' (or check safety) "
            "to recalculate the Need matrix and current Available resources."
        )
        desc.setStyleSheet("color: #64748B; font-size: 12px;")
        layout.addWidget(desc)

        # Three tables side by side: Allocation, Maximum, Need
        tables_row = QHBoxLayout()
        tables_row.setSpacing(14)

        # 1. Allocation Matrix
        alloc_col = QVBoxLayout()
        alloc_label = QLabel("Allocation Matrix (Current)")
        alloc_label.setStyleSheet("font-weight: 600; color: #1E293B; font-size: 13px;")
        alloc_col.addWidget(alloc_label)
        self.table_alloc = SmoothTableWidget(5, 3)
        self.table_alloc.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        self.table_alloc.cellChanged.connect(self._on_cell_changed)
        alloc_col.addWidget(self.table_alloc)
        tables_row.addLayout(alloc_col, stretch=1)

        # 2. Maximum Matrix
        max_col = QVBoxLayout()
        max_label = QLabel("Maximum Matrix (Claim)")
        max_label.setStyleSheet("font-weight: 600; color: #1E293B; font-size: 13px;")
        max_col.addWidget(max_label)
        self.table_max = SmoothTableWidget(5, 3)
        self.table_max.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        self.table_max.cellChanged.connect(self._on_cell_changed)
        max_col.addWidget(self.table_max)
        tables_row.addLayout(max_col, stretch=1)

        # 3. Need Matrix (Read-only)
        need_col = QVBoxLayout()
        need_label = QLabel("Need Matrix (Max − Alloc)")
        need_label.setStyleSheet("font-weight: 600; color: #1E293B; font-size: 13px;")
        need_col.addWidget(need_label)
        self.table_need = SmoothTableWidget(5, 3)
        self.table_need.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        need_col.addWidget(self.table_need)
        tables_row.addLayout(need_col, stretch=1)

        layout.addLayout(tables_row)
        self.content_layout.addWidget(matrices_card)

    def _build_safety_section(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        # Header row: Title + Run Button + Status Badge
        top_row = QHBoxLayout()
        title = QLabel("Banker's Safety Algorithm Verification")
        title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        top_row.addWidget(title)
        top_row.addStretch()

        self.btn_run_safety = QPushButton("Check Safety State")
        self.btn_run_safety.setStyleSheet(
            "background-color: #10B981; color: white; padding: 7px 18px; font-weight: 700; border-radius: 6px; font-size: 13px;"
        )
        self.btn_run_safety.clicked.connect(self._run_safety_check)
        top_row.addWidget(self.btn_run_safety)

        self.badge_safety = QLabel("STATUS: SAFE")
        self.badge_safety.setStyleSheet(
            "background-color: #D1FAE5; color: #065F46; padding: 6px 14px; border-radius: 6px; font-weight: 700;"
        )
        top_row.addWidget(self.badge_safety)
        layout.addLayout(top_row)

        # Safe sequence label
        self.label_sequence = QLabel("Safe Sequence: P1 → P3 → P4 → P0 → P2")
        self.label_sequence.setStyleSheet(
            "font-size: 14px; font-weight: 700; color: #1E293B; background: #F8FAFC; "
            "border: 1px solid #E2E8F0; padding: 8px 12px; border-radius: 6px;"
        )
        layout.addWidget(self.label_sequence)

        # Explanation label
        self.label_safety_explanation = QLabel(
            "Work vector initializes to Available. In each step, a process whose Need ≤ Work finishes and releases its Allocation back to Work."
        )
        self.label_safety_explanation.setWordWrap(True)
        self.label_safety_explanation.setStyleSheet("color: #475569; font-size: 12px;")
        layout.addWidget(self.label_safety_explanation)

        # Step by Step Execution Table
        self.table_safety_steps = SmoothTableWidget(0, 7)
        self.table_safety_steps.setHorizontalHeaderLabels([
            "Step", "Process", "Work Before", "Need Checked", "Allocation Added", "Work After", "Status / Explanation"
        ])
        self.table_safety_steps.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        layout.addWidget(self.table_safety_steps)

        self.content_layout.addWidget(card)

    def _build_request_and_release_section(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(14)

        # --- Request Card ---
        req_card = QFrame()
        req_card.setProperty("class", "card")
        req_layout = QVBoxLayout(req_card)
        req_layout.setContentsMargins(16, 14, 16, 14)
        req_layout.setSpacing(10)

        req_title = QLabel("Evaluate Resource Request")
        req_title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        req_layout.addWidget(req_title)

        req_desc = QLabel(
            "Tests: (1) Request ≤ Need, (2) Request ≤ Available, (3) Simulated state is SAFE. "
            "If safe, resources are allocated; otherwise rolled back."
        )
        req_desc.setWordWrap(True)
        req_desc.setStyleSheet("color: #64748B; font-size: 12px;")
        req_layout.addWidget(req_desc)

        req_form = QHBoxLayout()
        req_form.addWidget(QLabel("Process:"))
        self.combo_req_proc = QComboBox()
        req_form.addWidget(self.combo_req_proc)

        req_form.addWidget(QLabel("Request (A, B, C...):"))
        self.edit_req_vector = QLineEdit("1, 0, 2")
        self.edit_req_vector.setPlaceholderText("e.g. 1, 0, 2")
        req_form.addWidget(self.edit_req_vector)

        btn_req = QPushButton("Submit Request")
        btn_req.setStyleSheet(
            "background-color: #4F46E5; color: white; padding: 6px 14px; font-weight: 600; border-radius: 6px;"
        )
        btn_req.clicked.connect(self._submit_request)
        req_form.addWidget(btn_req)
        req_layout.addLayout(req_form)

        self.label_req_result = QLabel("No request submitted yet.")
        self.label_req_result.setWordWrap(True)
        self.label_req_result.setStyleSheet(
            "background: #F8FAFC; border: 1px solid #E2E8F0; padding: 8px; border-radius: 6px; font-size: 12px; color: #475569;"
        )
        req_layout.addWidget(self.label_req_result)
        row.addWidget(req_card, stretch=1)

        # --- Release Card ---
        rel_card = QFrame()
        rel_card.setProperty("class", "card")
        rel_layout = QVBoxLayout(rel_card)
        rel_layout.setContentsMargins(16, 14, 16, 14)
        rel_layout.setSpacing(10)

        rel_title = QLabel("Release Allocated Resources")
        rel_title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        rel_layout.addWidget(rel_title)

        rel_desc = QLabel(
            "Release resources currently held by a process back to Available pool. "
            "Validates release ≤ current allocation."
        )
        rel_desc.setWordWrap(True)
        rel_desc.setStyleSheet("color: #64748B; font-size: 12px;")
        rel_layout.addWidget(rel_desc)

        rel_form = QHBoxLayout()
        rel_form.addWidget(QLabel("Process:"))
        self.combo_rel_proc = QComboBox()
        rel_form.addWidget(self.combo_rel_proc)

        rel_form.addWidget(QLabel("Release (A, B, C...):"))
        self.edit_rel_vector = QLineEdit("1, 0, 0")
        self.edit_rel_vector.setPlaceholderText("e.g. 1, 0, 0")
        rel_form.addWidget(self.edit_rel_vector)

        btn_rel = QPushButton("Release Resources")
        btn_rel.setStyleSheet(
            "background-color: #0EA5E9; color: white; padding: 6px 14px; font-weight: 600; border-radius: 6px;"
        )
        btn_rel.clicked.connect(self._submit_release)
        rel_form.addWidget(btn_rel)
        rel_layout.addLayout(rel_form)

        self.label_rel_result = QLabel("No resources released yet.")
        self.label_rel_result.setWordWrap(True)
        self.label_rel_result.setStyleSheet(
            "background: #F8FAFC; border: 1px solid #E2E8F0; padding: 8px; border-radius: 6px; font-size: 12px; color: #475569;"
        )
        rel_layout.addWidget(self.label_rel_result)
        row.addWidget(rel_card, stretch=1)

        self.content_layout.addLayout(row)

    # ------------------------------------------------------------------
    # Data Population & Table Updates
    # ------------------------------------------------------------------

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
        self.card_last_op.set_subtitle("Standard 5P / 3R config")

    def _apply_custom_config(self) -> None:
        """Apply custom configuration from controls."""
        n_p = self.spin_processes.value()
        n_r = self.spin_resources.value()

        # Parse totals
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
        max_m = [[totals[j]] * n_r for j in range(n_p)]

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
        self.card_last_op.set_subtitle(f"{n_p} Processes, {n_r} Resources")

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
        """Handle user typing in Allocation or Maximum tables."""
        if self._updating_tables or not self.rm.is_configured:
            return
        # Debounce / immediate sync
        self._sync_matrices_from_tables(silent=True)

    def _on_table_edit_sync(self) -> None:
        """Manual trigger to sync matrices from tables."""
        self._sync_matrices_from_tables(silent=False)

    def _sync_matrices_from_tables(self, silent: bool = False) -> bool:
        """Read Allocation and Maximum tables and re-configure ResourceManager."""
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
        """Refresh Allocation, Maximum, Need tables and Available vector display."""
        if not self.rm.is_configured:
            return

        self._updating_tables = True
        state = self.rm.state
        n = state.num_processes
        m = state.num_resources

        # Update process combos
        self.combo_req_proc.clear()
        self.combo_rel_proc.clear()
        for p in state.process_names:
            self.combo_req_proc.addItem(p)
            self.combo_rel_proc.addItem(p)

        # Update StatCards
        self.card_processes.set_value(f"{n}")
        self.card_processes.set_subtitle(", ".join(state.process_names))
        self.card_resources.set_value(f"{m} Types")
        self.card_resources.set_subtitle(f"Total: {', '.join(str(x) for x in state.total)}")

        headers = list(state.resource_names)

        # Setup tables
        for table in (self.table_alloc, self.table_max, self.table_need):
            table.setRowCount(n)
            table.setColumnCount(m)
            table.setHorizontalHeaderLabels(headers)
            table.setVerticalHeaderLabels(state.process_names)

        # Populate Allocation & Maximum & Need
        for i in range(n):
            for j in range(m):
                # Alloc
                item_a = QTableWidgetItem(str(state.allocation[i][j]))
                item_a.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table_alloc.setItem(i, j, item_a)

                # Max
                item_m = QTableWidgetItem(str(state.maximum[i][j]))
                item_m.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table_max.setItem(i, j, item_m)

                # Need (read-only)
                item_n = QTableWidgetItem(str(state.need[i][j]))
                item_n.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if hasattr(Qt, "ItemFlag"):
                    item_n.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                self.table_need.setItem(i, j, item_n)

        # Available banner
        avail_str = ", ".join(f"{state.resource_names[j]}: {state.available[j]}" for j in range(m))
        self.label_available.setText(f"Available: [ {avail_str} ]")

        self._updating_tables = False

    def _refresh_need_and_available(self) -> None:
        """Update Need matrix and Available banner from current state."""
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

    # ------------------------------------------------------------------
    # Safety Check Execution
    # ------------------------------------------------------------------

    def _run_safety_check(self) -> None:
        """Execute Banker's safety algorithm and populate trace table."""
        if not self.rm.is_configured:
            return

        # Ensure latest table edits are committed
        self._sync_matrices_from_tables(silent=True)

        res: SafetyResult = self.rm.check_safety()

        if res.is_safe:
            self.badge_safety.setText("STATUS: SAFE")
            self.badge_safety.setStyleSheet(
                "background-color: #D1FAE5; color: #065F46; padding: 6px 14px; border-radius: 6px; font-weight: 700;"
            )
            seq_str = " → ".join(res.safe_sequence)
            self.label_sequence.setText(f"Safe Sequence: {seq_str}")
            self.card_status.set_value("SAFE")
            self.card_status.set_subtitle(f"Seq: {seq_str}")
        else:
            self.badge_safety.setText("STATUS: DEADLOCK / UNSAFE")
            self.badge_safety.setStyleSheet(
                "background-color: #FEE2E2; color: #991B1B; padding: 6px 14px; border-radius: 6px; font-weight: 700;"
            )
            blocked_str = ", ".join(res.unfinished_processes)
            self.label_sequence.setText(f"No complete safe sequence! Blocked: {blocked_str}")
            self.card_status.set_value("UNSAFE")
            self.card_status.set_subtitle(f"Blocked: {blocked_str}")

        self.label_safety_explanation.setText(res.explanation)

        # Populate execution steps table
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

    # ------------------------------------------------------------------
    # Resource Request Evaluation
    # ------------------------------------------------------------------

    def _submit_request(self) -> None:
        """Parse request vector and evaluate with Banker's Algorithm."""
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
                self.label_req_result.setStyleSheet("color: #EF4444; font-weight: 600; padding: 6px;")
                return
        except ValueError:
            self.label_req_result.setText("Error: Enter integer resource numbers separated by commas.")
            self.label_req_result.setStyleSheet("color: #EF4444; font-weight: 600; padding: 6px;")
            return

        result: RequestResult = self.rm.request_resources(p_name, req_vec)

        if result.approved:
            seq_str = " → ".join(result.resulting_safe_sequence)
            self.label_req_result.setText(
                f"✅ APPROVED: {result.reason} Resulting safe sequence: {seq_str}"
            )
            self.label_req_result.setStyleSheet(
                "background-color: #ECFDF5; color: #065F46; border: 1px solid #A7F3D0; "
                "padding: 8px; border-radius: 6px; font-weight: 600;"
            )
            self.card_last_op.set_value(f"Req {p_name} Granted")
            self.card_last_op.set_subtitle(f"{req_vec} allocated")
            # Refresh all tables with new state
            self._refresh_all_tables()
            self._run_safety_check()
        else:
            self.label_req_result.setText(f"❌ DENIED: {result.reason}")
            self.label_req_result.setStyleSheet(
                "background-color: #FEF2F2; color: #991B1B; border: 1px solid #FECACA; "
                "padding: 8px; border-radius: 6px; font-weight: 600;"
            )
            self.card_last_op.set_value(f"Req {p_name} Denied")
            self.card_last_op.set_subtitle("State preserved")

    # ------------------------------------------------------------------
    # Resource Release Evaluation
    # ------------------------------------------------------------------

    def _submit_release(self) -> None:
        """Parse release vector and execute resource release."""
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
                self.label_rel_result.setStyleSheet("color: #EF4444; font-weight: 600; padding: 6px;")
                return
        except ValueError:
            self.label_rel_result.setText("Error: Enter integer resource numbers separated by commas.")
            self.label_rel_result.setStyleSheet("color: #EF4444; font-weight: 600; padding: 6px;")
            return

        result: ReleaseResult = self.rm.release_resources(p_name, rel_vec)

        if result.success:
            self.label_rel_result.setText(f"✅ RELEASED: {result.reason}")
            self.label_rel_result.setStyleSheet(
                "background-color: #ECFDF5; color: #065F46; border: 1px solid #A7F3D0; "
                "padding: 8px; border-radius: 6px; font-weight: 600;"
            )
            self.card_last_op.set_value(f"Rel {p_name} OK")
            self.card_last_op.set_subtitle(f"{rel_vec} released")
            self._refresh_all_tables()
            self._run_safety_check()
        else:
            self.label_rel_result.setText(f"❌ FAILED: {result.reason}")
            self.label_rel_result.setStyleSheet(
                "background-color: #FEF2F2; color: #991B1B; border: 1px solid #FECACA; "
                "padding: 8px; border-radius: 6px; font-weight: 600;"
            )
            self.card_last_op.set_value(f"Rel {p_name} Failed")
            self.card_last_op.set_subtitle(result.reason)
