"""Virtual Memory and Page Replacement page for PRIME OS."""

from typing import List, Optional, Dict
from core.page_replacement.models import (
    PageReplacementAlgorithm, PageAccessStep, PageReplacementResult
)
from core.page_replacement.page_replacement_manager import PageReplacementManager
from ui.components.stat_card import StatCard
from ui.components.page_frame_view import PageFrameWidget
from ui.components.smooth_table import SmoothTableWidget
from ui.qt_compat import (
    Qt, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton, QFrame,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QLineEdit,
    QSpinBox, QComboBox, QSlider, QTimer, QScrollArea, QSizePolicy, QColor
)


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
        self.resize(720, 480)
        self._seq = reference_sequence
        self._frames = frame_count
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        title = QLabel("Page Replacement Algorithm Comparison")
        title.setStyleSheet("font-size: 16px; font-weight: 700;")
        layout.addWidget(title)

        info = QLabel(
            f"Reference Sequence: [{', '.join(str(p) for p in self._seq)}]\n"
            f"Configured Physical Frames: {self._frames} slots | Total Page References: {len(self._seq)}"
        )
        info.setStyleSheet("color: #64748B; font-size: 12px; line-height: 1.4;")
        layout.addWidget(info)

        # Run comparison
        results = PageReplacementManager.compare_algorithms(self._seq, self._frames)

        cards_row = QHBoxLayout()
        cards_row.setSpacing(16)

        for algo in [PageReplacementAlgorithm.FIFO, PageReplacementAlgorithm.LRU]:
            res = results[algo]
            card = self._create_result_card(res)
            cards_row.addWidget(card)

        layout.addLayout(cards_row)

        # Comparative analysis note
        fifo_faults = results[PageReplacementAlgorithm.FIFO].total_faults
        lru_faults = results[PageReplacementAlgorithm.LRU].total_faults

        if lru_faults < fifo_faults:
            summary_msg = f"LRU produced {fifo_faults - lru_faults} fewer page faults ({lru_faults} vs {fifo_faults}) by leveraging temporal locality."
        elif lru_faults > fifo_faults:
            summary_msg = f"FIFO produced {lru_faults - fifo_faults} fewer page faults on this specific sequence."
        else:
            summary_msg = f"Both FIFO and LRU produced identical fault counts ({fifo_faults} faults) for this reference sequence."

        analysis = QLabel(f"• Summary: {summary_msg}")
        analysis.setStyleSheet("font-size: 12px; font-weight: 600; color: #4F46E5; padding: 8px; background: #EEF2FF; border-radius: 6px;")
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
        card.setStyleSheet("background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; padding: 14px;")
        layout = QVBoxLayout(card)
        layout.setSpacing(8)

        t = QLabel(res.algorithm.value)
        t.setStyleSheet("font-size: 16px; font-weight: 700; color: #0EA5E9;")
        layout.addWidget(t)

        metrics = (
            f"• Total Hits: {res.total_hits}\n"
            f"• Total Faults: {res.total_faults}\n"
            f"• Hit Ratio: {res.hit_ratio:.1f}%\n"
            f"• Fault Ratio: {res.fault_ratio:.1f}%\n"
            f"• Replacements: {res.total_replacements}"
        )
        m_label = QLabel(metrics)
        m_label.setStyleSheet("color: #334155; font-size: 13px; line-height: 1.6;")
        layout.addWidget(m_label)

        layout.addStretch()
        return card


class VirtualMemoryPage(QWidget):
    """Interactive Virtual Memory demand paging and page replacement simulator."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._current_result: Optional[PageReplacementResult] = None
        self._current_step_index: int = -1  # -1 = before start
        self._playback_timer = QTimer(self)
        self._playback_timer.timeout.connect(self._on_playback_tick)
        self._setup_ui()
        self._load_default_workload()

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

        # 1. Header
        self._create_header()

        # 2. Key Metrics StatCards
        self._create_stat_cards()

        # 3. Workload Input & Configuration Panel
        self._create_input_panel()

        # 4. Playback Simulation Controls Bar
        self._create_playback_bar()

        # 5. Page Reference Sequence Stream
        self._create_sequence_stream_card()

        # 6. Physical Page Frame Slots Visualizer
        self._create_frame_visualizer_card()

        # 7. Step-by-Step Page Table
        self._create_step_table_card()

        self.scroll_area.setWidget(content)
        outer_layout.addWidget(self.scroll_area)

    def _create_header(self) -> None:
        header_frame = QFrame()
        header_frame.setProperty("class", "card")
        layout = QHBoxLayout(header_frame)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(16)

        text_vbox = QVBoxLayout()
        title = QLabel("Virtual Memory & Page Replacement")
        title.setStyleSheet("font-size: 18px; font-weight: 700;")
        desc = QLabel("Demand paging frame allocation, page fault analytics, and FIFO / LRU replacement policies.")
        desc.setStyleSheet("color: #64748B; font-size: 12px;")
        desc.setWordWrap(True)
        text_vbox.addWidget(title)
        text_vbox.addWidget(desc)
        layout.addLayout(text_vbox)

        layout.addStretch()
        self.content_layout.addWidget(header_frame)

    def _create_stat_cards(self) -> None:
        cards_grid = QGridLayout()
        cards_grid.setSpacing(12)
        cards_grid.setContentsMargins(0, 0, 0, 0)

        self.card_refs = StatCard("TOTAL REFERENCES", "0", "Page accesses", "#4F46E5")
        self.card_hits = StatCard("PAGE HITS", "0", "0% hit ratio", "#10B981")
        self.card_faults = StatCard("PAGE FAULTS", "0", "0% fault ratio", "#EF4444")
        self.card_hit_ratio = StatCard("HIT RATIO", "0.0%", "Paging efficiency", "#0EA5E9")
        self.card_fault_ratio = StatCard("FAULT RATIO", "0.0%", "Miss frequency", "#F59E0B")
        self.card_replaces = StatCard("REPLACEMENTS", "0", "Evicted frames", "#8B5CF6")

        cards_grid.addWidget(self.card_refs, 0, 0)
        cards_grid.addWidget(self.card_hits, 0, 1)
        cards_grid.addWidget(self.card_faults, 0, 2)
        cards_grid.addWidget(self.card_hit_ratio, 1, 0)
        cards_grid.addWidget(self.card_fault_ratio, 1, 1)
        cards_grid.addWidget(self.card_replaces, 1, 2)

        self.content_layout.addLayout(cards_grid)

    def _create_input_panel(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        title = QLabel("Simulation Configuration & Workload")
        title.setStyleSheet("font-size: 14px; font-weight: 700;")
        layout.addWidget(title)

        # Row 1: Reference Sequence input
        row1 = QHBoxLayout()
        row1.setSpacing(10)
        row1.addWidget(QLabel("Reference Sequence:"))
        self.ref_seq_input = QLineEdit("7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2")
        self.ref_seq_input.setMinimumWidth(160)
        row1.addWidget(self.ref_seq_input, stretch=1)
        layout.addLayout(row1)

        # Row 2: Parameters and Primary Execution
        row2 = QHBoxLayout()
        row2.setSpacing(10)

        row2.addWidget(QLabel("Frames:"))
        self.frames_spin = QSpinBox()
        self.frames_spin.setRange(1, 8)
        self.frames_spin.setValue(3)
        self.frames_spin.setFixedWidth(55)
        row2.addWidget(self.frames_spin)

        row2.addWidget(QLabel("Algorithm:"))
        self.algo_combo = QComboBox()
        self.algo_combo.addItems(["FIFO", "LRU"])
        self.algo_combo.setFixedWidth(90)
        row2.addWidget(self.algo_combo)

        self.btn_run = QPushButton("▶ Run Simulation")
        self.btn_run.setProperty("class", "btn_primary")
        self.btn_run.clicked.connect(self._on_run_simulation)
        row2.addWidget(self.btn_run)

        row2.addStretch()
        layout.addLayout(row2)

        # Status notification banner
        self.status_banner = QLabel("")
        self.status_banner.setStyleSheet("font-size: 12px; font-weight: 600; padding: 4px 8px; border-radius: 4px;")
        self.status_banner.setWordWrap(True)
        self.status_banner.setVisible(False)
        layout.addWidget(self.status_banner)

        # Row 3: Presets & Policy Comparison
        row3 = QHBoxLayout()
        row3.setSpacing(10)

        self.btn_sample = QPushButton("⚡ Load Sample (SRS 7.2)")
        self.btn_sample.setProperty("class", "btn_secondary")
        self.btn_sample.clicked.connect(self._load_default_workload)
        row3.addWidget(self.btn_sample)

        self.btn_compare = QPushButton("⚖ Compare FIFO vs LRU")
        self.btn_compare.setProperty("class", "btn_secondary")
        self.btn_compare.clicked.connect(self._on_compare_clicked)
        row3.addWidget(self.btn_compare)

        row3.addStretch()
        layout.addLayout(row3)
        self.content_layout.addWidget(card)

    def _create_playback_bar(self) -> None:
        bar = QFrame()
        bar.setStyleSheet("background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; padding: 6px 12px;")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(8)

        self.btn_playback_reset = QPushButton("↺ Reset")
        self.btn_playback_reset.setProperty("class", "btn_secondary")
        self.btn_playback_reset.clicked.connect(self._on_playback_reset)
        layout.addWidget(self.btn_playback_reset)

        self.btn_prev = QPushButton("◀ Prev")
        self.btn_prev.setProperty("class", "btn_secondary")
        self.btn_prev.clicked.connect(self._step_backward)
        layout.addWidget(self.btn_prev)

        self.btn_play_pause = QPushButton("▶ Play")
        self.btn_play_pause.setProperty("class", "btn_primary")
        self.btn_play_pause.clicked.connect(self._toggle_playback)
        layout.addWidget(self.btn_play_pause)

        self.btn_next = QPushButton("Next ▶")
        self.btn_next.setProperty("class", "btn_secondary")
        self.btn_next.clicked.connect(self._step_forward)
        layout.addWidget(self.btn_next)

        self.step_label = QLabel("Step: 0 / 0")
        self.step_label.setStyleSheet("font-weight: 700; font-size: 12px; color: #0F172A; min-width: 75px;")
        layout.addWidget(self.step_label)

        layout.addStretch()

        layout.addWidget(QLabel("Speed:"))
        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(100, 1000)
        self.speed_slider.setValue(400)
        self.speed_slider.setFixedWidth(90)
        self.speed_slider.valueChanged.connect(self._on_speed_changed)
        layout.addWidget(self.speed_slider)

        self.content_layout.addWidget(bar)

    def _create_sequence_stream_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        t = QLabel("Page Reference Sequence Stream")
        t.setStyleSheet("font-size: 13px; font-weight: 700;")
        layout.addWidget(t)

        scroll_stream = QScrollArea()
        scroll_stream.setWidgetResizable(True)
        scroll_stream.setFrameShape(QFrame.Shape.NoFrame)
        scroll_stream.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_stream.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_stream.setFixedHeight(46)

        stream_widget = QWidget()
        self.sequence_container = QHBoxLayout(stream_widget)
        self.sequence_container.setContentsMargins(0, 0, 0, 0)
        self.sequence_container.setSpacing(6)
        scroll_stream.setWidget(stream_widget)
        layout.addWidget(scroll_stream)

        self.content_layout.addWidget(card)

    def _create_frame_visualizer_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        t = QLabel("Physical Memory Frame Slots")
        t.setStyleSheet("font-size: 13px; font-weight: 700;")
        layout.addWidget(t)

        self.frame_widget = PageFrameWidget(self)
        layout.addWidget(self.frame_widget)

        self.content_layout.addWidget(card)

    def _create_step_table_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        t = QLabel("Step-by-Step Frame Access Table")
        t.setStyleSheet("font-size: 14px; font-weight: 700;")
        layout.addWidget(t)

        self.step_table = SmoothTableWidget(0, 6)
        self.step_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.step_table.verticalHeader().setVisible(False)
        self.step_table.setAlternatingRowColors(True)
        self.step_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.step_table.itemSelectionChanged.connect(self._on_table_row_selected)
        self.step_table.setMinimumHeight(300)
        self.step_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        layout.addWidget(self.step_table)

        self.content_layout.addWidget(card)

    def _load_default_workload(self) -> None:
        self.ref_seq_input.setText("7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2")
        self.frames_spin.setValue(3)
        self._on_run_simulation()

    def _show_message(self, text: str, is_error: bool = False) -> None:
        self.status_banner.setText(text)
        if is_error:
            self.status_banner.setStyleSheet("color: #EF4444; background: #FEE2E2; border: 1px solid #FCA5A5; padding: 4px 8px; border-radius: 4px;")
        else:
            self.status_banner.setStyleSheet("color: #10B981; background: #D1FAE5; border: 1px solid #6EE7B7; padding: 4px 8px; border-radius: 4px;")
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
        self._current_step_index = 0  # Start at first step

        self._update_metrics()
        self._populate_step_table()
        self._render_sequence_stream()
        self._render_current_step()

        self._show_message(
            f"Simulation executed: {algo.value} with {frame_count} frames. "
            f"Total Faults: {self._current_result.total_faults}, Total Hits: {self._current_result.total_hits}."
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

        res = self._current_result
        frame_cols = [f"Frame {i}" for i in range(res.frame_count)]
        headers = ["Step", "Page"] + frame_cols + ["Result", "Victim"]

        self.step_table.setColumnCount(len(headers))
        self.step_table.setHorizontalHeaderLabels(headers)
        self.step_table.setRowCount(len(res.steps))

        for row, step in enumerate(res.steps):
            self.step_table.setItem(row, 0, QTableWidgetItem(f"#{step.step_number}"))
            self.step_table.setItem(row, 1, QTableWidgetItem(str(step.page)))

            for f_idx in range(res.frame_count):
                val = step.frames_after[f_idx] if f_idx < len(step.frames_after) else None
                f_item = QTableWidgetItem(str(val) if val is not None else "—")
                # Highlight frame that was accessed in this step
                if f_idx == step.frame_index:
                    f_item.setBackground(QColor("#ECFDF5" if step.is_hit else "#FEF3C7"))
                self.step_table.setItem(row, 2 + f_idx, f_item)

            res_item = QTableWidgetItem("✓ HIT" if step.is_hit else "✗ FAULT")
            res_item.setForeground(QColor("#10B981" if step.is_hit else "#EF4444"))
            self.step_table.setItem(row, 2 + res.frame_count, res_item)

            victim_str = f"Page {step.victim_page}" if step.victim_page is not None else "—"
            self.step_table.setItem(row, 3 + res.frame_count, QTableWidgetItem(victim_str))

    def _render_sequence_stream(self) -> None:
        while self.sequence_container.count():
            item = self.sequence_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not self._current_result:
            return

        seq = self._current_result.reference_sequence
        for idx, page in enumerate(seq):
            badge = QLabel(str(page))
            badge.setFixedSize(32, 32)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

            if idx == self._current_step_index:
                badge.setStyleSheet("background: #4F46E5; color: #FFFFFF; font-weight: 700; border-radius: 6px; border: 2px solid #312E81;")
            elif idx < self._current_step_index:
                step = self._current_result.steps[idx]
                if step.is_hit:
                    badge.setStyleSheet("background: #D1FAE5; color: #065F46; font-weight: 600; border-radius: 6px; border: 1px solid #10B981;")
                else:
                    badge.setStyleSheet("background: #FEE2E2; color: #991B1B; font-weight: 600; border-radius: 6px; border: 1px solid #EF4444;")
            else:
                badge.setStyleSheet("background: #F1F5F9; color: #64748B; font-weight: 600; border-radius: 6px; border: 1px solid #CBD5E1;")

            self.sequence_container.addWidget(badge)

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
                status_summary=f"Step {step.step_number}: Page {step.page} -> {'HIT in Frame ' + str(step.frame_index) if step.is_hit else ('FAULT (Replaced Page ' + str(step.victim_page) + ')') if step.victim_page is not None else ('FAULT (Loaded in Frame ' + str(step.frame_index) + ')')}"
            )
            # Select table row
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
        self.btn_play_pause.setText("⏸ Pause")
        self._playback_timer.start(self.speed_slider.value())

    def _pause_playback(self) -> None:
        self._playback_timer.stop()
        self.btn_play_pause.setText("▶ Play")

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
