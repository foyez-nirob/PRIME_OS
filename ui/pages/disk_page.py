"""Disk Scheduling Page for PRIME OS."""

from typing import List, Optional, Dict
from core.disk.models import (
    DiskConfig,
    DiskResult,
    Direction,
    MovementType,
)
from core.disk.validation import DiskValidationError, parse_request_string
from core.disk.disk_scheduler import DiskScheduler
from ui.components.stat_card import StatCard
from ui.components.smooth_table import SmoothTableWidget
from ui.components.disk_trajectory_widget import DiskTrajectoryWidget
from ui.qt_compat import (
    Qt, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton, QFrame,
    QTableWidgetItem, QScrollArea, QSizePolicy, QSpinBox, QComboBox, QLineEdit,
    QMessageBox, QColor, QFont
)


class DiskPage(QWidget):
    """Disk Scheduling Page implementing FCFS, SSTF, SCAN, C-SCAN, LOOK, and C-LOOK."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._current_config = DiskScheduler.STANDARD_EXAMPLE
        self._current_result: Optional[DiskResult] = None
        self._active_algorithm: str = "FCFS"
        self._current_step_index: int = 0  # For step-forward execution

        self._setup_ui()
        self._run_current_simulation()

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
        self._build_algorithm_selector_card()
        self._build_visualization_card()
        self._build_movements_table_card()
        self._build_comparison_card()

        self.scroll_area.setWidget(content)
        outer_layout.addWidget(self.scroll_area)

    def _build_header(self) -> None:
        header_frame = QFrame()
        header_frame.setProperty("class", "card")
        header_layout = QVBoxLayout(header_frame)
        header_layout.setContentsMargins(16, 14, 16, 14)
        header_layout.setSpacing(4)

        title = QLabel("Disk Scheduling Simulator")
        title.setStyleSheet("font-size: 18px; font-weight: 700; color: #0F172A;")
        desc = QLabel(
            "Simulate secondary storage cylinder head positioning using FCFS, SSTF, SCAN (Elevator), C-SCAN, LOOK, and C-LOOK. "
            "Analyze head trajectory plots, total cylinders traversed, seek distance metrics, and multi-algorithm comparative performance."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size: 13px; color: #475569;")

        header_layout.addWidget(title)
        header_layout.addWidget(desc)
        self.content_layout.addWidget(header_frame)

    def _build_stat_cards(self) -> None:
        cards_grid = QHBoxLayout()
        cards_grid.setSpacing(12)

        self.card_total_mov = StatCard(
            title="TOTAL HEAD MOVEMENT",
            value="640 Cylinders",
            subtitle="Cylinders traversed",
            tag="Seek Total"
        )
        self.card_avg_mov = StatCard(
            title="AVERAGE SEEK DISTANCE",
            value="80.0 Cylinders/req",
            subtitle="Per serviced request",
            tag="Efficiency"
        )
        self.card_serviced = StatCard(
            title="REQUESTS SERVICED",
            value="8 / 8",
            subtitle="All I/O fulfilled",
            tag="Queue"
        )
        self.card_final_head = StatCard(
            title="FINAL HEAD POSITION",
            value="Cylinder 67",
            subtitle="Terminal seek location",
            tag="Position"
        )

        cards_grid.addWidget(self.card_total_mov)
        cards_grid.addWidget(self.card_avg_mov)
        cards_grid.addWidget(self.card_serviced)
        cards_grid.addWidget(self.card_final_head)
        self.content_layout.addLayout(cards_grid)

    def _build_config_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        title = QLabel("Disk Geometry & Workload Configuration")
        title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        layout.addWidget(title)

        row1 = QHBoxLayout()
        row1.setSpacing(14)

        # Min cylinder
        row1.addWidget(QLabel("Min Cylinder:"))
        self.spin_min = QSpinBox()
        self.spin_min.setRange(0, 10000)
        self.spin_min.setValue(0)
        row1.addWidget(self.spin_min)

        # Max cylinder
        row1.addWidget(QLabel("Max Cylinder:"))
        self.spin_max = QSpinBox()
        self.spin_max.setRange(1, 10000)
        self.spin_max.setValue(199)
        row1.addWidget(self.spin_max)

        # Initial head
        row1.addWidget(QLabel("Initial Head:"))
        self.spin_head = QSpinBox()
        self.spin_head.setRange(0, 10000)
        self.spin_head.setValue(53)
        row1.addWidget(self.spin_head)

        # Initial direction
        row1.addWidget(QLabel("Initial Direction:"))
        self.combo_dir = QComboBox()
        self.combo_dir.addItem("Right (Increasing / Up)", "right")
        self.combo_dir.addItem("Left (Decreasing / Down)", "left")
        row1.addWidget(self.combo_dir)

        layout.addLayout(row1)

        # Row 2: Request queue line edit & buttons
        row2 = QHBoxLayout()
        row2.setSpacing(12)

        row2.addWidget(QLabel("Request Queue:"))
        self.edit_queue = QLineEdit("98, 183, 37, 122, 14, 124, 65, 67")
        self.edit_queue.setPlaceholderText("e.g. 98, 183, 37, 122, 14, 124, 65, 67")
        row2.addWidget(self.edit_queue, stretch=1)

        btn_apply = QPushButton("Apply Workload")
        btn_apply.setStyleSheet(
            "background-color: #4F46E5; color: white; padding: 6px 14px; font-weight: 600; border-radius: 6px;"
        )
        btn_apply.clicked.connect(self._on_apply_config)
        row2.addWidget(btn_apply)

        btn_std = QPushButton("Load Standard Example")
        btn_std.setStyleSheet(
            "background-color: #0EA5E9; color: white; padding: 6px 14px; font-weight: 600; border-radius: 6px;"
        )
        btn_std.clicked.connect(self._load_standard_example)
        row2.addWidget(btn_std)

        btn_reset = QPushButton("Reset")
        btn_reset.setStyleSheet(
            "background-color: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; padding: 6px 12px; font-weight: 600; border-radius: 6px;"
        )
        btn_reset.clicked.connect(self._on_reset)
        row2.addWidget(btn_reset)

        layout.addLayout(row2)
        self.content_layout.addWidget(card)

    def _build_algorithm_selector_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        top_row = QHBoxLayout()
        title = QLabel("Select Scheduling Algorithm")
        title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        top_row.addWidget(title)
        top_row.addStretch()

        # Playback controls
        self.btn_run_all = QPushButton("▶ Run All Steps")
        self.btn_run_all.setStyleSheet(
            "background-color: #10B981; color: white; padding: 6px 16px; font-weight: 700; border-radius: 6px;"
        )
        self.btn_run_all.clicked.connect(self._on_run_all_steps)
        top_row.addWidget(self.btn_run_all)

        self.btn_step_fwd = QPushButton("⏭ Step Forward")
        self.btn_step_fwd.setStyleSheet(
            "background-color: #4F46E5; color: white; padding: 6px 14px; font-weight: 600; border-radius: 6px;"
        )
        self.btn_step_fwd.clicked.connect(self._on_step_forward)
        top_row.addWidget(self.btn_step_fwd)

        self.btn_step_reset = QPushButton("↺ Reset Playback")
        self.btn_step_reset.setStyleSheet(
            "background-color: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; padding: 6px 12px; font-weight: 600; border-radius: 6px;"
        )
        self.btn_step_reset.clicked.connect(self._on_step_reset)
        top_row.addWidget(self.btn_step_reset)

        layout.addLayout(top_row)

        # Algorithm selection buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        self._algo_buttons: Dict[str, QPushButton] = {}

        for algo_name in ["FCFS", "SSTF", "SCAN", "C-SCAN", "LOOK", "C-LOOK"]:
            btn = QPushButton(algo_name)
            btn.setStyleSheet(
                "background-color: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; "
                "padding: 8px 16px; font-weight: 700; border-radius: 6px;"
            )
            btn.clicked.connect(lambda checked=False, name=algo_name: self._on_select_algorithm(name))
            self._algo_buttons[algo_name] = btn
            btn_row.addWidget(btn)

        layout.addLayout(btn_row)

        # Highlight default algorithm
        self._highlight_algo_button("FCFS")

        # Algorithm description label
        self.label_algo_desc = QLabel(DiskScheduler.ALGORITHM_DESCRIPTIONS["FCFS"])
        self.label_algo_desc.setWordWrap(True)
        self.label_algo_desc.setStyleSheet(
            "background: #F8FAFC; border: 1px solid #E2E8F0; padding: 10px 14px; border-radius: 6px; font-size: 13px; color: #334155;"
        )
        layout.addWidget(self.label_algo_desc)

        self.content_layout.addWidget(card)

    def _build_visualization_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        top_row = QHBoxLayout()
        title = QLabel("Disk Head Movement Trajectory (Cylinder vs Seek Step)")
        title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        top_row.addWidget(title)
        top_row.addStretch()

        self.label_step_status = QLabel("Showing: All steps completed")
        self.label_step_status.setStyleSheet("font-size: 12px; font-weight: 600; color: #059669;")
        top_row.addWidget(self.label_step_status)
        layout.addLayout(top_row)

        # The custom trajectory canvas
        self.trajectory_widget = DiskTrajectoryWidget()
        layout.addWidget(self.trajectory_widget)

        self.content_layout.addWidget(card)

    def _build_movements_table_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        title = QLabel("Individual Head Seek Segments")
        title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        layout.addWidget(title)

        self.table_movements = SmoothTableWidget(0, 6)
        self.table_movements.setHorizontalHeaderLabels([
            "Step", "From Cylinder", "To Cylinder", "Seek Distance", "Movement Type", "Description"
        ])
        self.table_movements.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        layout.addWidget(self.table_movements)

        self.content_layout.addWidget(card)

    def _build_comparison_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        top_row = QHBoxLayout()
        title = QLabel("Multi-Algorithm Performance Comparison")
        title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        top_row.addWidget(title)
        top_row.addStretch()

        btn_compare = QPushButton("📊 Compare All 6 Algorithms")
        btn_compare.setStyleSheet(
            "background-color: #4F46E5; color: white; padding: 6px 16px; font-weight: 700; border-radius: 6px;"
        )
        btn_compare.clicked.connect(self._run_all_algorithms_comparison)
        top_row.addWidget(btn_compare)
        layout.addLayout(top_row)

        desc = QLabel(
            "Evaluates all six algorithms against the exact same initial cylinder head and request queue. "
            "The algorithm with the lowest total head movement for the active workload is highlighted."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #64748B; font-size: 12px;")
        layout.addWidget(desc)

        self.table_comparison = SmoothTableWidget(6, 5)
        self.table_comparison.setHorizontalHeaderLabels([
            "Algorithm", "Service Order", "Total Head Movement", "Avg Movement / Req", "Workload Performance"
        ])
        self.table_comparison.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        layout.addWidget(self.table_comparison)

        self.content_layout.addWidget(card)

    # ------------------------------------------------------------------
    # Simulation Logic & UI Updates
    # ------------------------------------------------------------------

    def _run_current_simulation(self) -> None:
        """Execute selected algorithm with current configuration."""
        try:
            res = DiskScheduler.run(self._active_algorithm, self._current_config)
            self._current_result = res
            self._current_step_index = len(res.full_path) - 1

            self._update_stat_cards(res)
            self._update_movements_table(res)
            self.trajectory_widget.set_result(res, self._current_step_index)
            self.label_step_status.setText(f"Showing: All {len(res.movements)} steps completed")
            self.label_step_status.setStyleSheet("font-size: 12px; font-weight: 600; color: #059669;")

            # Also refresh comparison table
            self._run_all_algorithms_comparison()
        except DiskValidationError as e:
            QMessageBox.warning(self, "Simulation Error", str(e))

    def _update_stat_cards(self, res: DiskResult) -> None:
        self.card_total_mov.set_value(f"{res.total_movement} Cylinders")
        self.card_total_mov.set_subtitle(f"Algorithm: {res.algorithm_name}")

        self.card_avg_mov.set_value(f"{res.average_movement:.1f} Cylinders/req")
        self.card_avg_mov.set_subtitle(f"{res.requests_serviced} requests total")

        self.card_serviced.set_value(f"{res.requests_serviced} / {len(res.config.requests)}")
        self.card_serviced.set_subtitle("Requests serviced")

        self.card_final_head.set_value(f"Cylinder {res.final_head}")
        self.card_final_head.set_subtitle(f"Started at {res.config.initial_head}")

    def _update_movements_table(self, res: DiskResult, limit: Optional[int] = None) -> None:
        movs = res.movements if limit is None else res.movements[:limit]
        self.table_movements.setRowCount(len(movs))

        for r, m in enumerate(movs):
            step_item = QTableWidgetItem(str(m.step_number))
            from_item = QTableWidgetItem(str(m.from_cylinder))
            to_item = QTableWidgetItem(str(m.to_cylinder))
            dist_item = QTableWidgetItem(str(m.distance))
            type_item = QTableWidgetItem(m.movement_type.value.upper())
            desc_item = QTableWidgetItem(m.description)

            step_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            from_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            to_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            dist_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            type_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.table_movements.setItem(r, 0, step_item)
            self.table_movements.setItem(r, 1, from_item)
            self.table_movements.setItem(r, 2, to_item)
            self.table_movements.setItem(r, 3, dist_item)
            self.table_movements.setItem(r, 4, type_item)
            self.table_movements.setItem(r, 5, desc_item)

    # ------------------------------------------------------------------
    # Step-by-Step Playback
    # ------------------------------------------------------------------

    def _on_run_all_steps(self) -> None:
        if not self._current_result:
            return
        self._current_step_index = len(self._current_result.full_path) - 1
        self.trajectory_widget.set_step_limit(self._current_step_index)
        self._update_movements_table(self._current_result, self._current_step_index)
        self.label_step_status.setText(f"Showing: All {len(self._current_result.movements)} steps completed")
        self.label_step_status.setStyleSheet("font-size: 12px; font-weight: 600; color: #059669;")

    def _on_step_forward(self) -> None:
        if not self._current_result:
            return
        total = len(self._current_result.full_path) - 1
        if self._current_step_index < total:
            self._current_step_index += 1
            self.trajectory_widget.set_step_limit(self._current_step_index)
            self._update_movements_table(self._current_result, self._current_step_index)
            self.label_step_status.setText(f"Showing: Step {self._current_step_index} / {total}")
            self.label_step_status.setStyleSheet("font-size: 12px; font-weight: 600; color: #4F46E5;")

    def _on_step_reset(self) -> None:
        self._current_step_index = 0
        self.trajectory_widget.set_step_limit(0)
        self._update_movements_table(self._current_result, 0)
        self.label_step_status.setText("Showing: Initial head position (Step 0)")
        self.label_step_status.setStyleSheet("font-size: 12px; font-weight: 600; color: #64748B;")

    # ------------------------------------------------------------------
    # Configuration Handlers
    # ------------------------------------------------------------------

    def _on_apply_config(self) -> None:
        min_c = self.spin_min.value()
        max_c = self.spin_max.value()
        head = self.spin_head.value()
        dir_val = Direction.RIGHT if self.combo_dir.currentData() == "right" else Direction.LEFT

        try:
            reqs = parse_request_string(self.edit_queue.text(), min_c, max_c)
        except DiskValidationError as e:
            QMessageBox.warning(self, "Invalid Requests", str(e))
            return

        new_config = DiskConfig(
            min_cylinder=min_c,
            max_cylinder=max_c,
            initial_head=head,
            requests=reqs,
            direction=dir_val,
        )

        try:
            self._current_config = new_config
            self._run_current_simulation()
        except DiskValidationError as e:
            QMessageBox.warning(self, "Configuration Error", str(e))

    def _load_standard_example(self) -> None:
        cfg = DiskScheduler.STANDARD_EXAMPLE
        self.spin_min.setValue(cfg.min_cylinder)
        self.spin_max.setValue(cfg.max_cylinder)
        self.spin_head.setValue(cfg.initial_head)
        self.edit_queue.setText(", ".join(str(x) for x in cfg.requests))
        self.combo_dir.setCurrentIndex(0 if cfg.direction == Direction.RIGHT else 1)

        self._current_config = cfg
        self._run_current_simulation()

    def _on_reset(self) -> None:
        self.spin_min.setValue(0)
        self.spin_max.setValue(199)
        self.spin_head.setValue(0)
        self.edit_queue.setText("")
        self._current_config = DiskConfig(min_cylinder=0, max_cylinder=199, initial_head=0, requests=[])
        self._run_current_simulation()

    def _on_select_algorithm(self, algo_name: str) -> None:
        self._active_algorithm = algo_name
        self._highlight_algo_button(algo_name)
        self.label_algo_desc.setText(DiskScheduler.ALGORITHM_DESCRIPTIONS.get(algo_name, ""))
        self._run_current_simulation()

    def _highlight_algo_button(self, active_name: str) -> None:
        for name, btn in self._algo_buttons.items():
            if name == active_name:
                btn.setStyleSheet(
                    "background-color: #4F46E5; color: white; border: 1px solid #4338CA; "
                    "padding: 8px 16px; font-weight: 700; border-radius: 6px;"
                )
            else:
                btn.setStyleSheet(
                    "background-color: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; "
                    "padding: 8px 16px; font-weight: 700; border-radius: 6px;"
                )

    # ------------------------------------------------------------------
    # Comparison Engine
    # ------------------------------------------------------------------

    def _run_all_algorithms_comparison(self) -> None:
        results = DiskScheduler.compare_all(self._current_config)
        self.table_comparison.setRowCount(len(results))

        # Find minimum movement among non-empty results
        min_mov = min((r.total_movement for r in results.values()), default=0)

        for r_idx, (name, res) in enumerate(results.items()):
            is_best = (res.total_movement == min_mov and res.requests_serviced > 0)
            seq_str = ", ".join(str(x) for x in res.service_order) if res.service_order else "(empty)"

            name_item = QTableWidgetItem(name)
            seq_item = QTableWidgetItem(seq_str)
            mov_item = QTableWidgetItem(f"{res.total_movement} cyl")
            avg_item = QTableWidgetItem(f"{res.average_movement:.1f} cyl/req")
            badge_item = QTableWidgetItem("⭐ LOWEST MOVEMENT" if is_best else "Standard")

            name_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            mov_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            avg_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            badge_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            if is_best:
                name_item.setForeground(QColor("#059669"))
                mov_item.setForeground(QColor("#059669"))
                badge_item.setForeground(QColor("#059669"))

            self.table_comparison.setItem(r_idx, 0, name_item)
            self.table_comparison.setItem(r_idx, 1, seq_item)
            self.table_comparison.setItem(r_idx, 2, mov_item)
            self.table_comparison.setItem(r_idx, 3, avg_item)
            self.table_comparison.setItem(r_idx, 4, badge_item)
