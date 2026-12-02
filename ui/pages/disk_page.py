"""Disk Scheduling Page for PRIME OS."""

from typing import Optional, Dict
from core.disk.models import (
    DiskConfig,
    DiskResult,
    Direction,
)
from core.disk.validation import DiskValidationError, parse_request_string
from core.disk.disk_scheduler import DiskScheduler
from ui.components.stat_card import StatCard
from ui.components.telemetry_strip import TelemetryStrip
from ui.components.smooth_table import SmoothTableWidget
from ui.components.disk_trajectory_widget import DiskTrajectoryWidget
from ui.components.icons import render_icon
from ui.themes.theme_manager import ThemeManager, get_mono_font
from ui.qt_compat import (
    Qt, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QTableWidgetItem, QHeaderView, QScrollArea, QSplitter, QSizePolicy,
    QSpinBox, QComboBox, QLineEdit, QMessageBox, QColor, QSize
)


def _polish(widget: QWidget) -> None:
    if hasattr(widget, "style") and widget.style() is not None:
        widget.style().unpolish(widget)
        widget.style().polish(widget)


class DiskPage(QWidget):
    """Disk Scheduling Page (Trajectory Lab: FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK)."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._current_config = DiskScheduler.STANDARD_EXAMPLE
        self._current_result: Optional[DiskResult] = None
        self._active_algorithm: str = "FCFS"
        self._current_step_index: int = 0
        self._theme_mgr = ThemeManager.get_instance()

        self._setup_ui()
        self._theme_mgr.theme_changed.connect(self._on_theme_changed)
        self._run_current_simulation()

    def _on_theme_changed(self, *_args: object) -> None:
        self._sync_theme_icons()
        if self._current_result:
            self._run_all_algorithms_comparison()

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

        self._build_config_card()
        self._build_stat_cards()
        self._build_trajectory_lab_card()
        self._build_lower_split()

        self.scroll_area.setWidget(content)
        outer_layout.addWidget(self.scroll_area)
        self._sync_theme_icons()

    def _build_config_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "content_card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        row1 = QHBoxLayout()
        row1.setSpacing(8)

        lbl_min = QLabel("Min Cyl")
        lbl_min.setProperty("class", "field_label")
        row1.addWidget(lbl_min)
        self.spin_min = QSpinBox()
        self.spin_min.setRange(0, 10000)
        self.spin_min.setValue(0)
        self.spin_min.setFixedWidth(68)
        row1.addWidget(self.spin_min)

        lbl_max = QLabel("Max Cyl")
        lbl_max.setProperty("class", "field_label")
        row1.addWidget(lbl_max)
        self.spin_max = QSpinBox()
        self.spin_max.setRange(1, 10000)
        self.spin_max.setValue(199)
        self.spin_max.setFixedWidth(68)
        row1.addWidget(self.spin_max)

        lbl_head = QLabel("Head")
        lbl_head.setProperty("class", "field_label")
        row1.addWidget(lbl_head)
        self.spin_head = QSpinBox()
        self.spin_head.setRange(0, 10000)
        self.spin_head.setValue(53)
        self.spin_head.setFixedWidth(68)
        row1.addWidget(self.spin_head)

        lbl_dir = QLabel("Direction")
        lbl_dir.setProperty("class", "field_label")
        row1.addWidget(lbl_dir)
        self.combo_dir = QComboBox()
        self.combo_dir.addItem("Right (Increasing)", "right")
        self.combo_dir.addItem("Left (Decreasing)", "left")
        self.combo_dir.setMinimumWidth(130)
        row1.addWidget(self.combo_dir)
        row1.addStretch()
        layout.addLayout(row1)

        div = QFrame()
        div.setProperty("class", "hairline_h")
        layout.addWidget(div)

        row2 = QHBoxLayout()
        row2.setSpacing(8)

        lbl_q = QLabel("Request Queue")
        lbl_q.setProperty("class", "field_label")
        row2.addWidget(lbl_q)

        self.edit_queue = QLineEdit("98, 183, 37, 122, 14, 124, 65, 67")
        self.edit_queue.setPlaceholderText("e.g. 98, 183, 37, 122, 14, 124, 65, 67")
        self.edit_queue.setFont(get_mono_font(11))
        row2.addWidget(self.edit_queue, stretch=1)

        btn_apply = QPushButton("Apply Workload")
        btn_apply.setProperty("class", "btn_primary")
        btn_apply.clicked.connect(self._on_apply_config)
        row2.addWidget(btn_apply)

        btn_std = QPushButton("Standard Example")
        btn_std.setProperty("class", "btn_secondary")
        btn_std.clicked.connect(self._load_standard_example)
        row2.addWidget(btn_std)

        self.btn_reset_cfg = QPushButton("Reset")
        self.btn_reset_cfg.setProperty("class", "btn_ghost")
        self.btn_reset_cfg.setIconSize(QSize(14, 14))
        self.btn_reset_cfg.clicked.connect(self._on_reset)
        row2.addWidget(self.btn_reset_cfg)

        layout.addLayout(row2)
        self.content_layout.addWidget(card)

    def _build_stat_cards(self) -> None:
        self.card_total_mov = StatCard(title="Total Seek", value="640 Cylinders", subtitle="Cylinders moved")
        self.card_avg_mov = StatCard(title="Average Seek", value="80.0 Cylinders/req", subtitle="Per request")
        self.card_serviced = StatCard(title="Serviced", value="8 / 8", subtitle="I/O requests")
        self.card_final_head = StatCard(title="Final Head", value="Cylinder 67", subtitle="End cylinder")

        strip = TelemetryStrip([
            self.card_total_mov,
            self.card_avg_mov,
            self.card_serviced,
            self.card_final_head,
        ])
        self.content_layout.addWidget(strip)

    def _build_trajectory_lab_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "content_card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        # Row 1: Segmented 6-algorithm bar + Playback Status
        algo_row = QHBoxLayout()
        algo_row.setSpacing(6)
        self._algo_buttons: Dict[str, QPushButton] = {}

        for algo_name in ["FCFS", "SSTF", "SCAN", "C-SCAN", "LOOK", "C-LOOK"]:
            btn = QPushButton(algo_name)
            btn.setProperty("class", "seg_btn")
            btn.setProperty("active", "true" if algo_name == "FCFS" else "false")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _c=False, name=algo_name: self._on_select_algorithm(name))
            self._algo_buttons[algo_name] = btn
            algo_row.addWidget(btn)

        algo_row.addStretch()

        self.label_step_status = QLabel("Showing: All steps completed")
        self.label_step_status.setProperty("class", "status_banner")
        self.label_step_status.setProperty("status", "safe")
        self.label_step_status.setFont(get_mono_font(11, bold=True))
        algo_row.addWidget(self.label_step_status)
        layout.addLayout(algo_row)

        self.label_algo_desc = QLabel(DiskScheduler.ALGORITHM_DESCRIPTIONS["FCFS"])
        self.label_algo_desc.setWordWrap(True)
        self.label_algo_desc.setProperty("class", "inset_well")
        self.label_algo_desc.setContentsMargins(10, 6, 10, 6)
        layout.addWidget(self.label_algo_desc)

        self.trajectory_widget = DiskTrajectoryWidget()
        layout.addWidget(self.trajectory_widget)

        # Playback controls cleanly anchored beneath canvas
        play_row = QHBoxLayout()
        play_row.setSpacing(8)

        self.btn_step_reset = QPushButton("Reset Playback")
        self.btn_step_reset.setProperty("class", "btn_secondary")
        self.btn_step_reset.setIconSize(QSize(14, 14))
        self.btn_step_reset.clicked.connect(self._on_step_reset)
        play_row.addWidget(self.btn_step_reset)

        self.btn_step_fwd = QPushButton("Step Forward")
        self.btn_step_fwd.setProperty("class", "btn_secondary")
        self.btn_step_fwd.setIconSize(QSize(14, 14))
        self.btn_step_fwd.clicked.connect(self._on_step_forward)
        play_row.addWidget(self.btn_step_fwd)

        self.btn_run_all = QPushButton("Run All Steps")
        self.btn_run_all.setProperty("class", "btn_primary")
        self.btn_run_all.setIconSize(QSize(14, 14))
        self.btn_run_all.clicked.connect(self._on_run_all_steps)
        play_row.addWidget(self.btn_run_all)

        play_row.addStretch()
        layout.addLayout(play_row)

        self.content_layout.addWidget(card)

    def _build_lower_split(self) -> None:
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        # Left (46%): Seek Segments Table
        mov_card = QFrame()
        mov_card.setProperty("class", "content_card")
        mov_card.setMinimumWidth(320)
        m_layout = QVBoxLayout(mov_card)
        m_layout.setContentsMargins(14, 12, 14, 14)
        m_layout.setSpacing(8)

        m_title = QLabel("Head Seek Segments")
        m_title.setProperty("class", "section_title")
        m_layout.addWidget(m_title)

        self.table_movements = SmoothTableWidget(0, 6)
        self.table_movements.setHorizontalHeaderLabels([
            "Step", "From", "To", "Dist", "Type", "Description"
        ])
        for c in range(5):
            self.table_movements.horizontalHeader().setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
        self.table_movements.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.table_movements.verticalHeader().setVisible(False)
        self.table_movements.setMinimumHeight(210)
        self.table_movements.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        m_layout.addWidget(self.table_movements)
        splitter.addWidget(mov_card)

        # Right (54%): Multi-Algorithm Comparison Table
        comp_card = QFrame()
        comp_card.setProperty("class", "content_card")
        comp_card.setMinimumWidth(340)
        c_layout = QVBoxLayout(comp_card)
        c_layout.setContentsMargins(14, 12, 14, 14)
        c_layout.setSpacing(8)

        comp_top = QHBoxLayout()
        c_title = QLabel("Compare All 6 Algorithms")
        c_title.setProperty("class", "section_title")
        comp_top.addWidget(c_title)
        comp_top.addStretch()

        btn_compare = QPushButton("Re-Evaluate")
        btn_compare.setProperty("class", "btn_secondary")
        btn_compare.clicked.connect(self._run_all_algorithms_comparison)
        comp_top.addWidget(btn_compare)
        c_layout.addLayout(comp_top)

        self.table_comparison = SmoothTableWidget(6, 5)
        self.table_comparison.setHorizontalHeaderLabels([
            "Algo", "Service Order", "Total Seek", "Avg / Req", "Efficiency"
        ])
        self.table_comparison.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table_comparison.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for c in (2, 3, 4):
            self.table_comparison.horizontalHeader().setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
        self.table_comparison.verticalHeader().setVisible(False)
        self.table_comparison.setMinimumHeight(210)
        self.table_comparison.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        c_layout.addWidget(self.table_comparison)
        splitter.addWidget(comp_card)

        splitter.setStretchFactor(0, 46)
        splitter.setStretchFactor(1, 54)
        self.content_layout.addWidget(splitter)

    def _sync_theme_icons(self, *_args: object) -> None:
        t = self._theme_mgr.tokens
        self.btn_run_all.setIcon(render_icon("play", t["surface"], 14))
        self.btn_step_fwd.setIcon(render_icon("step_fwd", t["text_secondary"], 14))
        self.btn_step_reset.setIcon(render_icon("reset", t["text_secondary"], 14))
        self.btn_reset_cfg.setIcon(render_icon("reset", t["text_secondary"], 14))

    def _run_current_simulation(self) -> None:
        try:
            res = DiskScheduler.run(self._active_algorithm, self._current_config)
            self._current_result = res
            self._current_step_index = len(res.full_path) - 1

            self._update_stat_cards(res)
            self._update_movements_table(res)
            self.trajectory_widget.set_result(res, self._current_step_index)
            self.label_step_status.setText(f"Showing: All {len(res.movements)} steps completed")
            self.label_step_status.setProperty("status", "safe")
            _polish(self.label_step_status)

            self._run_all_algorithms_comparison()
        except DiskValidationError as e:
            QMessageBox.warning(self, "Simulation Error", str(e))

    def _update_stat_cards(self, res: DiskResult) -> None:
        self.card_total_mov.set_value(f"{res.total_movement} Cylinders")
        self.card_total_mov.set_subtitle(f"Policy: {res.algorithm_name}")

        self.card_avg_mov.set_value(f"{res.average_movement:.1f} Cylinders/req")
        self.card_avg_mov.set_subtitle(f"{res.requests_serviced} requests")

        self.card_serviced.set_value(f"{res.requests_serviced} / {len(res.config.requests)}")
        self.card_serviced.set_subtitle("Serviced")

        self.card_final_head.set_value(f"Cylinder {res.final_head}")
        self.card_final_head.set_subtitle(f"Start: {res.config.initial_head}")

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

    def _on_run_all_steps(self) -> None:
        if not self._current_result:
            return
        self._current_step_index = len(self._current_result.full_path) - 1
        self.trajectory_widget.set_step_limit(self._current_step_index)
        self._update_movements_table(self._current_result, self._current_step_index)
        self.label_step_status.setText(f"Showing: All {len(self._current_result.movements)} steps completed")
        self.label_step_status.setProperty("status", "safe")
        _polish(self.label_step_status)

    def _on_step_forward(self) -> None:
        if not self._current_result:
            return
        total = len(self._current_result.full_path) - 1
        if self._current_step_index < total:
            self._current_step_index += 1
            self.trajectory_widget.set_step_limit(self._current_step_index)
            self._update_movements_table(self._current_result, self._current_step_index)
            self.label_step_status.setText(f"Showing: Step {self._current_step_index} / {total}")
            self.label_step_status.setProperty("status", "warn")
            _polish(self.label_step_status)

    def _on_step_reset(self) -> None:
        self._current_step_index = 0
        self.trajectory_widget.set_step_limit(0)
        self._update_movements_table(self._current_result, 0)
        self.label_step_status.setText("Showing: Initial head position (Step 0)")
        self.label_step_status.setProperty("status", "")
        _polish(self.label_step_status)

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
            btn.setProperty("active", "true" if name == active_name else "false")
            _polish(btn)

    def _run_all_algorithms_comparison(self) -> None:
        t = self._theme_mgr.tokens
        results = DiskScheduler.compare_all(self._current_config)
        self.table_comparison.setRowCount(len(results))

        min_mov = min((r.total_movement for r in results.values()), default=0)

        for r_idx, (name, res) in enumerate(results.items()):
            is_best = (res.total_movement == min_mov and res.requests_serviced > 0)
            seq_str = ", ".join(str(x) for x in res.service_order) if res.service_order else "(empty)"

            name_item = QTableWidgetItem(name)
            seq_item = QTableWidgetItem(seq_str)
            mov_item = QTableWidgetItem(f"{res.total_movement} cyl")
            avg_item = QTableWidgetItem(f"{res.average_movement:.1f} cyl/req")
            badge_item = QTableWidgetItem("LOWEST MOVEMENT" if is_best else "Standard")

            name_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            mov_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            avg_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            badge_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            if is_best:
                accent_c = QColor(t["accent"])
                name_item.setForeground(accent_c)
                mov_item.setForeground(accent_c)
                badge_item.setForeground(accent_c)

            self.table_comparison.setItem(r_idx, 0, name_item)
            self.table_comparison.setItem(r_idx, 1, seq_item)
            self.table_comparison.setItem(r_idx, 2, mov_item)
            self.table_comparison.setItem(r_idx, 3, avg_item)
            self.table_comparison.setItem(r_idx, 4, badge_item)
