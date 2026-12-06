"""Virtual Memory and Page Replacement page for PRIME OS."""

from typing import List, Optional
from core.page_replacement.models import (
    PageReplacementAlgorithm, PageReplacementResult
)
from core.page_replacement.page_replacement_manager import PageReplacementManager
from ui.components.stat_card import StatCard
from ui.components.telemetry_strip import TelemetryStrip
from ui.components.page_frame_view import PageFrameWidget
from ui.components.smooth_table import SmoothTableWidget
from ui.components.icons import render_icon
from ui.themes.theme_manager import ThemeManager, get_mono_font
from ui.qt_compat import (
    Qt, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QLineEdit,
    QSpinBox, QComboBox, QSlider, QTimer, QScrollArea, QSizePolicy, QColor, QSize
)


def _polish(widget: QWidget) -> None:
    if hasattr(widget, "style") and widget.style() is not None:
        widget.style().unpolish(widget)
        widget.style().polish(widget)


def _rgba_str(color_hex: str, alpha: int) -> str:
    c = QColor(color_hex)
    return f"rgba({c.red()}, {c.green()}, {c.blue()}, {alpha})"


class ComparePageReplacementDialog(QDialog):
    """Side-by-side comparison modal between FIFO and LRU on identical inputs."""

    def __init__(
        self,
        reference_sequence: List[int],
        frame_count: int,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("FIFO vs LRU Page Replacement Comparison")
        self.resize(720, 440)
        self._seq = reference_sequence
        self._frames = frame_count
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        title = QLabel("Page Replacement Algorithm Comparison")
        title.setProperty("class", "section_title")
        layout.addWidget(title)

        info = QLabel(
            f"Reference Sequence: [{', '.join(str(p) for p in self._seq)}]\n"
            f"Physical Frames: {self._frames} slots  |  Total References: {len(self._seq)}"
        )
        info.setProperty("class", "mono_well")
        info.setWordWrap(True)
        layout.addWidget(info)

        results = PageReplacementManager.compare_algorithms(self._seq, self._frames)

        cards_row = QHBoxLayout()
        cards_row.setSpacing(14)

        for algo in [PageReplacementAlgorithm.FIFO, PageReplacementAlgorithm.LRU]:
            res = results[algo]
            cards_row.addWidget(self._create_result_card(res))

        layout.addLayout(cards_row, stretch=1)

        fifo_faults = results[PageReplacementAlgorithm.FIFO].total_faults
        lru_faults = results[PageReplacementAlgorithm.LRU].total_faults

        if lru_faults < fifo_faults:
            summary_msg = f"LRU produced {fifo_faults - lru_faults} fewer page faults ({lru_faults} vs {fifo_faults}) via temporal locality."
        elif lru_faults > fifo_faults:
            summary_msg = f"FIFO produced {lru_faults - fifo_faults} fewer page faults ({fifo_faults} vs {lru_faults}) on this sequence."
        else:
            summary_msg = f"FIFO and LRU produced identical fault counts ({fifo_faults} faults) on this sequence."

        analysis = QLabel(summary_msg)
        analysis.setProperty("class", "status_banner")
        analysis.setProperty("status", "safe")
        analysis.setWordWrap(True)
        layout.addWidget(analysis)

        close_row = QHBoxLayout()
        close_row.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setProperty("class", "btn_secondary")
        close_btn.clicked.connect(self.accept)
        close_row.addWidget(close_btn)
        layout.addLayout(close_row)

    def _create_result_card(self, res: PageReplacementResult) -> QFrame:
        card = QFrame()
        card.setProperty("class", "content_card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)

        t = QLabel(res.algorithm.value)
        t.setProperty("class", "section_title")
        layout.addWidget(t)

        metrics = (
            f"Total Hits:     {res.total_hits}\n"
            f"Total Faults:   {res.total_faults}\n"
            f"Hit Ratio:      {res.hit_ratio:.1f}%\n"
            f"Fault Ratio:    {res.fault_ratio:.1f}%\n"
            f"Replacements:   {res.total_replacements}"
        )
        m_label = QLabel(metrics)
        m_label.setProperty("class", "mono_well")
        layout.addWidget(m_label)

        layout.addStretch()
        return card


class VirtualMemoryPage(QWidget):
    """Interactive Virtual Memory demand paging workbench (Cycle-by-Cycle Studio)."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._current_result: Optional[PageReplacementResult] = None
        self._current_step_index: int = -1
        self._theme_mgr = ThemeManager.get_instance()
        self._playback_timer = QTimer(self)
        self._playback_timer.timeout.connect(self._on_playback_tick)
        self._setup_ui()
        self._theme_mgr.theme_changed.connect(self._on_theme_changed)
        self._load_default_workload()

    def _on_theme_changed(self, *_args: object) -> None:
        self._sync_theme_icons()
        self._populate_step_table()
        self._render_sequence_stream()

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

        self._create_input_panel()
        self._create_stat_cards()
        self._create_paging_studio_card()
        self._create_step_table_card()

        self.scroll_area.setWidget(content)
        outer_layout.addWidget(self.scroll_area)
        self._sync_theme_icons()

    def _create_input_panel(self) -> None:
        card = QFrame()
        card.setProperty("class", "content_card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        # Row 1: Sequence, Frames, Policy, Run
        row1 = QHBoxLayout()
        row1.setSpacing(8)

        lbl_seq = QLabel("Reference Stream")
        lbl_seq.setProperty("class", "field_label")
        row1.addWidget(lbl_seq)

        self.ref_seq_input = QLineEdit("7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2")
        self.ref_seq_input.setMinimumWidth(180)
        self.ref_seq_input.setFont(get_mono_font(11))
        row1.addWidget(self.ref_seq_input, stretch=1)

        lbl_frames = QLabel("Frames")
        lbl_frames.setProperty("class", "field_label")
        row1.addWidget(lbl_frames)

        self.frames_spin = QSpinBox()
        self.frames_spin.setRange(1, 8)
        self.frames_spin.setValue(3)
        self.frames_spin.setFixedWidth(56)
        row1.addWidget(self.frames_spin)

        lbl_algo = QLabel("Policy")
        lbl_algo.setProperty("class", "field_label")
        row1.addWidget(lbl_algo)

        self.algo_combo = QComboBox()
        self.algo_combo.addItems(["FIFO", "LRU"])
        self.algo_combo.setFixedWidth(84)
        row1.addWidget(self.algo_combo)

        self.btn_run = QPushButton("Run Simulation")
        self.btn_run.setProperty("class", "btn_primary")
        self.btn_run.setIconSize(QSize(14, 14))
        self.btn_run.clicked.connect(self._on_run_simulation)
        row1.addWidget(self.btn_run)

        layout.addLayout(row1)

        div = QFrame()
        div.setProperty("class", "hairline_h")
        layout.addWidget(div)

        # Row 2: Presets & Comparison
        row2 = QHBoxLayout()
        row2.setSpacing(8)

        self.btn_sample = QPushButton("Load Sample (SRS 7.2)")
        self.btn_sample.setProperty("class", "btn_secondary")
        self.btn_sample.clicked.connect(self._load_default_workload)
        row2.addWidget(self.btn_sample)

        self.btn_compare = QPushButton("Compare FIFO vs LRU")
        self.btn_compare.setProperty("class", "btn_secondary")
        self.btn_compare.clicked.connect(self._on_compare_clicked)
        row2.addWidget(self.btn_compare)

        row2.addStretch()
        layout.addLayout(row2)

        self.status_banner = QLabel("")
        self.status_banner.setProperty("class", "status_banner")
        self.status_banner.setProperty("status", "")
        self.status_banner.setWordWrap(True)
        self.status_banner.setVisible(False)
        layout.addWidget(self.status_banner)

        self.content_layout.addWidget(card)

    def _create_stat_cards(self) -> None:
        self.card_refs = StatCard("References", "0", "Accesses")
        self.card_hits = StatCard("Page Hits", "0", "0% ratio")
        self.card_faults = StatCard("Page Faults", "0", "0% ratio")
        self.card_hit_ratio = StatCard("Hit Ratio", "0.0%", "Efficiency")
        self.card_fault_ratio = StatCard("Fault Ratio", "0.0%", "Miss rate")
        self.card_replaces = StatCard("Evictions", "0", "Replaced")

        strip = TelemetryStrip([
            self.card_refs,
            self.card_hits,
            self.card_faults,
            self.card_hit_ratio,
            self.card_fault_ratio,
            self.card_replaces,
        ])
        self.content_layout.addWidget(strip)

    def _create_paging_studio_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "content_card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        stream_hdr = QHBoxLayout()
        t_stream = QLabel("Reference Sequence & Physical Frame Visualizer")
        t_stream.setProperty("class", "section_title")
        stream_hdr.addWidget(t_stream)
        stream_hdr.addStretch()

        self.step_label = QLabel("Step: 0 / 0")
        self.step_label.setProperty("class", "mono_well")
        stream_hdr.addWidget(self.step_label)
        layout.addLayout(stream_hdr)

        scroll_stream = QScrollArea()
        scroll_stream.setWidgetResizable(True)
        scroll_stream.setFrameShape(QFrame.Shape.NoFrame)
        scroll_stream.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_stream.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_stream.setFixedHeight(42)

        stream_widget = QWidget()
        self.sequence_container = QHBoxLayout(stream_widget)
        self.sequence_container.setContentsMargins(0, 2, 0, 2)
        self.sequence_container.setSpacing(6)
        scroll_stream.setWidget(stream_widget)
        layout.addWidget(scroll_stream)

        self.frame_widget = PageFrameWidget(self)
        layout.addWidget(self.frame_widget)

        # Integrated Transport Strip
        playback_row = QHBoxLayout()
        playback_row.setSpacing(8)

        self.btn_playback_reset = QPushButton("Reset")
        self.btn_playback_reset.setProperty("class", "btn_secondary")
        self.btn_playback_reset.setIconSize(QSize(14, 14))
        self.btn_playback_reset.clicked.connect(self._on_playback_reset)
        playback_row.addWidget(self.btn_playback_reset)

        self.btn_prev = QPushButton("Prev")
        self.btn_prev.setProperty("class", "btn_secondary")
        self.btn_prev.setIconSize(QSize(14, 14))
        self.btn_prev.clicked.connect(self._step_backward)
        playback_row.addWidget(self.btn_prev)

        self.btn_play_pause = QPushButton("Play")
        self.btn_play_pause.setProperty("class", "btn_action_primary")
        self.btn_play_pause.setIconSize(QSize(14, 14))
        self.btn_play_pause.setMinimumWidth(84)
        self.btn_play_pause.clicked.connect(self._toggle_playback)
        playback_row.addWidget(self.btn_play_pause)

        self.btn_next = QPushButton("Next")
        self.btn_next.setProperty("class", "btn_secondary")
        self.btn_next.setIconSize(QSize(14, 14))
        self.btn_next.clicked.connect(self._step_forward)
        playback_row.addWidget(self.btn_next)

        playback_row.addSpacing(12)

        spd_lbl = QLabel("Cadence")
        spd_lbl.setProperty("class", "field_label")
        playback_row.addWidget(spd_lbl)

        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(100, 1000)
        self.speed_slider.setValue(400)
        self.speed_slider.setFixedWidth(100)
        self.speed_slider.valueChanged.connect(self._on_speed_changed)
        playback_row.addWidget(self.speed_slider)

        playback_row.addStretch()
        layout.addLayout(playback_row)

        self.content_layout.addWidget(card)

    def _create_step_table_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "content_card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        t = QLabel("Step-by-Step Frame Access Trace")
        t.setProperty("class", "section_title")
        layout.addWidget(t)

        self.step_table = SmoothTableWidget(0, 6)
        self.step_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.step_table.verticalHeader().setVisible(False)
        self.step_table.setAlternatingRowColors(True)
        self.step_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.step_table.itemSelectionChanged.connect(self._on_table_row_selected)
        self.step_table.setMinimumHeight(260)
        self.step_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        layout.addWidget(self.step_table)

        self.content_layout.addWidget(card)

    def _sync_theme_icons(self, *_args: object) -> None:
        t = self._theme_mgr.tokens
        self.btn_run.setIcon(render_icon("play", t["surface"], 14))
        self.btn_playback_reset.setIcon(render_icon("reset", t["text_secondary"], 14))
        self.btn_prev.setIcon(render_icon("step_back", t["text_secondary"], 14))
        self.btn_next.setIcon(render_icon("step_fwd", t["text_secondary"], 14))
        self._sync_play_button()

    def _sync_play_button(self) -> None:
        t = self._theme_mgr.tokens
        if self._playback_timer.isActive():
            self.btn_play_pause.setText("Pause")
            self.btn_play_pause.setIcon(render_icon("pause", t["surface"], 14))
        else:
            self.btn_play_pause.setText("Play")
            self.btn_play_pause.setIcon(render_icon("play", t["surface"], 14))

    def _load_default_workload(self) -> None:
        self.ref_seq_input.setText("7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2")
        self.frames_spin.setValue(3)
        self._on_run_simulation()

    def _show_message(self, text: str, is_error: bool = False) -> None:
        self.status_banner.setText(text)
        self.status_banner.setProperty("status", "error" if is_error else "safe")
        _polish(self.status_banner)
        self.status_banner.setVisible(True)

    def _on_run_simulation(self) -> None:
        raw_seq = self.ref_seq_input.text()
        try:
            seq = PageReplacementManager.parse_reference_sequence(raw_seq)
        except ValueError as e:
            self._show_message(str(e), is_error=True)
            return

        if not seq:
            self._show_message("Reference sequence cannot be empty.", is_error=True)
            return

        frame_count = self.frames_spin.value()
        algo_str = self.algo_combo.currentText()
        algo = PageReplacementAlgorithm.from_string(algo_str)

        self._current_result = PageReplacementManager.run_simulation(algo, seq, frame_count)
        self._current_step_index = 0

        self._update_metrics()
        self._populate_step_table()
        self._render_sequence_stream()
        self._render_current_step()

        self._show_message(
            f"Simulated {algo.value} ({frame_count} frames): "
            f"{self._current_result.total_faults} faults, {self._current_result.total_hits} hits."
        )

    def _update_metrics(self) -> None:
        if not self._current_result:
            return
        res = self._current_result
        self.card_refs.set_value(str(res.total_references))
        self.card_hits.set_value(str(res.total_hits))
        self.card_hits.set_subtitle(f"{res.hit_ratio:.1f}% ratio")
        self.card_faults.set_value(str(res.total_faults))
        self.card_faults.set_subtitle(f"{res.fault_ratio:.1f}% ratio")
        self.card_hit_ratio.set_value(f"{res.hit_ratio:.1f}%")
        self.card_fault_ratio.set_value(f"{res.fault_ratio:.1f}%")
        self.card_replaces.set_value(str(res.total_replacements))

    def _populate_step_table(self) -> None:
        if not self._current_result:
            return

        t = self._theme_mgr.tokens
        is_dark = self._theme_mgr.is_dark
        alpha_cell = 42 if is_dark else 30

        res = self._current_result
        frame_cols = [f"Frame {i}" for i in range(res.frame_count)]
        headers = ["Step", "Page"] + frame_cols + ["Result", "Victim"]

        self.step_table.setColumnCount(len(headers))
        self.step_table.setHorizontalHeaderLabels(headers)
        self.step_table.setRowCount(len(res.steps))

        hit_bg = QColor(t["success"])
        hit_bg.setAlpha(alpha_cell)
        miss_bg = QColor(t["warning"])
        miss_bg.setAlpha(alpha_cell)

        for row, step in enumerate(res.steps):
            self.step_table.setItem(row, 0, QTableWidgetItem(f"#{step.step_number}"))
            self.step_table.setItem(row, 1, QTableWidgetItem(str(step.page)))

            for f_idx in range(res.frame_count):
                val = step.frames_after[f_idx] if f_idx < len(step.frames_after) else None
                f_item = QTableWidgetItem(str(val) if val is not None else "—")
                if f_idx == step.frame_index:
                    f_item.setBackground(hit_bg if step.is_hit else miss_bg)
                self.step_table.setItem(row, 2 + f_idx, f_item)

            res_item = QTableWidgetItem("HIT" if step.is_hit else "FAULT")
            res_item.setForeground(QColor(t["success"] if step.is_hit else t["error"]))
            self.step_table.setItem(row, 2 + res.frame_count, res_item)

            victim_str = f"Page {step.victim_page}" if step.victim_page is not None else "—"
            self.step_table.setItem(row, 3 + res.frame_count, QTableWidgetItem(victim_str))

            for col in range(len(headers)):
                it = self.step_table.item(row, col)
                if it:
                    it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

    def _jump_to_step(self, step_idx: int) -> None:
        if not self._current_result or not self._current_result.steps:
            return
        self._current_step_index = max(0, min(step_idx, len(self._current_result.steps) - 1))
        self._render_current_step()

    def _render_sequence_stream(self) -> None:
        while self.sequence_container.count():
            item = self.sequence_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not self._current_result:
            return

        t = self._theme_mgr.tokens
        is_dark = self._theme_mgr.is_dark
        alpha_past = 45 if is_dark else 34

        seq = self._current_result.reference_sequence
        for idx, page in enumerate(seq):
            pill = QPushButton(str(page))
            pill.setFixedSize(30, 30)
            pill.setFont(get_mono_font(11, bold=(idx == self._current_step_index)))
            pill.setCursor(Qt.CursorShape.PointingHandCursor)
            pill.clicked.connect(lambda _c=False, i=idx: self._jump_to_step(i))

            if idx == self._current_step_index:
                pill.setStyleSheet(
                    f"background-color: {t['accent']}; color: {t['surface']}; "
                    f"border: 1.5px solid {t['accent_hover']}; border-radius: 5px; font-weight: 700;"
                )
            elif idx < self._current_step_index:
                step = self._current_result.steps[idx]
                c = t["success"] if step.is_hit else t["error"]
                pill.setStyleSheet(
                    f"background-color: {_rgba_str(c, alpha_past)}; color: {c}; "
                    f"border: 1px solid {c}; border-radius: 5px; font-weight: 600;"
                )
            else:
                pill.setStyleSheet(
                    f"background-color: {t['surface_subtle']}; color: {t['text_secondary']}; "
                    f"border: 1px solid {t['border']}; border-radius: 5px; font-weight: 500;"
                )

            self.sequence_container.addWidget(pill)

        self.sequence_container.addStretch()

    def _render_current_step(self) -> None:
        if not self._current_result or not self._current_result.steps:
            return

        total_steps = len(self._current_result.steps)
        if 0 <= self._current_step_index < total_steps:
            step = self._current_result.steps[self._current_step_index]
            self.step_label.setText(f"Step: {step.step_number} / {total_steps}")
            self.frame_widget.set_data(
                frames=step.frames_after,
                frame_count=self._current_result.frame_count,
                highlighted_frame=step.frame_index,
                is_hit=step.is_hit,
                victim_page=step.victim_page,
                status_summary=(
                    f"Step {step.step_number}: Page {step.page} -> "
                    f"{'HIT in Frame ' + str(step.frame_index) if step.is_hit else ('FAULT (Evicted Page ' + str(step.victim_page) + ')') if step.victim_page is not None else ('FAULT (Loaded in Frame ' + str(step.frame_index) + ')')}"
                ),
            )
            self.step_table.selectRow(self._current_step_index)
        else:
            self.step_label.setText(f"Step: 0 / {total_steps}")
            self.frame_widget.set_data(
                frames=[None] * self._current_result.frame_count,
                frame_count=self._current_result.frame_count,
                highlighted_frame=None,
                is_hit=False,
                victim_page=None,
                status_summary="Initial state: All physical memory frames are empty."
            )
            self.step_table.clearSelection()

        self._render_sequence_stream()

    def _on_playback_reset(self) -> None:
        self._pause_playback()
        self._current_step_index = -1
        self._render_current_step()

    def _step_forward(self) -> None:
        if not self._current_result or not self._current_result.steps:
            return
        if self._current_step_index < len(self._current_result.steps) - 1:
            self._current_step_index += 1
            self._render_current_step()
        else:
            self._pause_playback()

    def _step_backward(self) -> None:
        if not self._current_result:
            return
        if self._current_step_index > -1:
            self._current_step_index -= 1
            self._render_current_step()

    def _toggle_playback(self) -> None:
        if self._playback_timer.isActive():
            self._pause_playback()
        else:
            self._start_playback()

    def _start_playback(self) -> None:
        if not self._current_result or not self._current_result.steps:
            return
        if self._current_step_index >= len(self._current_result.steps) - 1:
            self._current_step_index = -1
        self._playback_timer.start(self.speed_slider.value())
        self._sync_play_button()

    def _pause_playback(self) -> None:
        self._playback_timer.stop()
        self._sync_play_button()

    def _on_playback_tick(self) -> None:
        if not self._current_result:
            self._pause_playback()
            return
        if self._current_step_index < len(self._current_result.steps) - 1:
            self._current_step_index += 1
            self._render_current_step()
        else:
            self._pause_playback()

    def _on_speed_changed(self, val: int) -> None:
        if self._playback_timer.isActive():
            self._playback_timer.setInterval(val)

    def _on_compare_clicked(self) -> None:
        if not self._current_result:
            return
        dialog = ComparePageReplacementDialog(
            self._current_result.reference_sequence,
            self._current_result.frame_count,
            self
        )
        dialog.exec()

    def _on_table_row_selected(self) -> None:
        selected_items = self.step_table.selectedItems()
        if selected_items:
            row = selected_items[0].row()
            if row != self._current_step_index:
                self._current_step_index = row
                self._render_current_step()
