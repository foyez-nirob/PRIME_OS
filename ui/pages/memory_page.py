"""Contiguous Memory Management page for PRIME OS."""

from typing import List, Optional
from core.memory.memory_block import MemoryBlock
from core.memory.allocation_strategy import AllocationStrategy
from core.memory.allocation import (
    AllocationRequest, MemoryAllocationError, StrategyComparisonResult
)
from core.memory.memory_manager import MemoryManager
from core.process.process_manager import ProcessManager
from ui.components.stat_card import StatCard
from ui.components.telemetry_strip import TelemetryStrip
from ui.components.memory_map import MemoryMapWidget
from ui.components.smooth_table import SmoothTableWidget
from ui.components.icons import render_icon
from ui.themes.theme_manager import ThemeManager
from ui.qt_compat import (
    Qt, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QLineEdit,
    QSpinBox, QMessageBox, QComboBox, QScrollArea, QSplitter, QSizePolicy,
    QColor, QSize
)


def _polish(widget: QWidget) -> None:
    if hasattr(widget, "style") and widget.style() is not None:
        widget.style().unpolish(widget)
        widget.style().polish(widget)


class CompareStrategiesDialog(QDialog):
    """Dialog displaying a side-by-side comparison of First-Fit, Best-Fit, and Worst-Fit."""

    def __init__(self, memory_manager: MemoryManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Allocation Strategy Comparison")
        self.resize(880, 560)
        self._manager = memory_manager
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        title = QLabel("Allocation Strategy Comparison (First-Fit vs Best-Fit vs Worst-Fit)")
        title.setProperty("class", "section_title")
        layout.addWidget(title)

        desc = QLabel(
            "Each strategy is evaluated against an independent clone of the current memory layout with identical "
            "allocation requests. Active simulator state is completely preserved."
        )
        desc.setWordWrap(True)
        desc.setProperty("class", "muted_text")
        layout.addWidget(desc)

        workload_frame = QFrame()
        workload_frame.setProperty("class", "inset_well")
        workload_layout = QHBoxLayout(workload_frame)
        workload_layout.setContentsMargins(12, 10, 12, 10)
        workload_layout.setSpacing(10)
        lbl = QLabel("Test Allocation Sizes (comma-separated):")
        lbl.setProperty("class", "field_label")
        workload_layout.addWidget(lbl)

        self.sizes_input = QLineEdit("150, 280, 100, 220")
        workload_layout.addWidget(self.sizes_input, stretch=1)

        run_btn = QPushButton("Run Comparison")
        run_btn.setProperty("class", "btn_primary")
        run_btn.clicked.connect(self._run_comparison)
        workload_layout.addWidget(run_btn)
        layout.addWidget(workload_frame)

        self.cards_layout = QHBoxLayout()
        self.cards_layout.setSpacing(12)
        layout.addLayout(self.cards_layout, stretch=1)

        close_row = QHBoxLayout()
        close_row.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setProperty("class", "btn_secondary")
        close_btn.clicked.connect(self.accept)
        close_row.addWidget(close_btn)
        layout.addLayout(close_row)

        self._run_comparison()

    def _run_comparison(self) -> None:
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        raw_text = self.sizes_input.text()
        sizes: List[int] = []
        for s in raw_text.replace(";", ",").split(","):
            s_clean = s.strip()
            if s_clean.isdigit() and int(s_clean) > 0:
                sizes.append(int(s_clean))

        if not sizes:
            sizes = [150, 280, 100, 220]

        requests = [
            AllocationRequest(allocation_id=f"R{idx+1}", size=sz)
            for idx, sz in enumerate(sizes)
        ]

        results = self._manager.compare_strategies(requests)

        for strategy in [AllocationStrategy.FIRST_FIT, AllocationStrategy.BEST_FIT, AllocationStrategy.WORST_FIT]:
            res = results[strategy]
            card = self._create_strategy_card(res, len(requests))
            self.cards_layout.addWidget(card)

    def _create_strategy_card(self, res: StrategyComparisonResult, total_reqs: int) -> QFrame:
        card = QFrame()
        card.setProperty("class", "content_card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 14, 14, 14)
        card_layout.setSpacing(10)

        st_title = QLabel(res.strategy.value)
        st_title.setProperty("class", "section_title")
        card_layout.addWidget(st_title)

        succ_count = len(res.succeeded_requests)
        succ_label = QLabel(f"Allocated: {succ_count} / {total_reqs} requests")
        succ_label.setProperty("class", "status_banner")
        succ_label.setProperty("status", "safe" if succ_count == total_reqs else "warn")
        card_layout.addWidget(succ_label)

        stats_text = (
            f"Succeeded: {', '.join(res.succeeded_requests) if res.succeeded_requests else 'None'}\n"
            f"Failed: {', '.join(res.failed_requests) if res.failed_requests else 'None'}\n"
            f"Final Allocated: {res.final_allocated} u\n"
            f"Final Free: {res.final_free} u\n"
            f"Free Blocks: {res.free_block_count}\n"
            f"Largest Free: {res.largest_free_block} u\n"
            f"External Frag: {'Detected' if res.external_fragmentation else 'None'}"
        )
        stats_label = QLabel(stats_text)
        stats_label.setProperty("class", "mono_well")
        stats_label.setWordWrap(True)
        card_layout.addWidget(stats_label)

        mini_map = MemoryMapWidget()
        mini_map.setFixedHeight(96)
        blocks = [
            MemoryBlock(
                start_address=b["start_address"],
                size=b["size"],
                is_allocated=b["is_allocated"],
                allocation_id=b["allocation_id"],
                name=b["name"]
            )
            for b in res.blocks_summary
        ]
        mini_map.set_data(blocks, self._manager.total_size)
        card_layout.addWidget(mini_map)

        card_layout.addStretch()
        return card


class MemoryPage(QWidget):
    """Contiguous Memory Management page for PRIME OS (Memory Strip Workbench)."""

    def __init__(
        self,
        memory_manager: Optional[MemoryManager] = None,
        process_manager: Optional[ProcessManager] = None,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.memory_manager = memory_manager if memory_manager is not None else MemoryManager(1000)
        self.process_manager = process_manager
        self._next_id_char = ord("A")
        self._theme_mgr = ThemeManager.get_instance()
        self._setup_ui()
        self._theme_mgr.theme_changed.connect(self._on_theme_changed)
        self.refresh()

    def _on_theme_changed(self, *_args: object) -> None:
        self._sync_theme_icons()
        self.refresh()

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

        self._create_header_and_config()
        self._create_stat_cards()
        self._create_memory_map_card()
        self._create_allocation_controls()
        self._create_tables_section()
        self._create_educational_note()

        self.scroll_area.setWidget(content)
        outer_layout.addWidget(self.scroll_area)
        self._sync_theme_icons()

    def _create_header_and_config(self) -> None:
        header_frame = QFrame()
        header_frame.setProperty("class", "content_card")
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(16, 12, 16, 12)
        header_layout.setSpacing(12)

        text_vbox = QVBoxLayout()
        text_vbox.setSpacing(2)
        title = QLabel("Physical Memory Configuration")
        title.setProperty("class", "section_title")
        desc = QLabel("Dynamic variable-partition allocation, hole coalescing, and fragmentation tracking.")
        desc.setProperty("class", "muted_text")
        desc.setWordWrap(True)
        text_vbox.addWidget(title)
        text_vbox.addWidget(desc)
        header_layout.addLayout(text_vbox, stretch=1)

        cap_lbl = QLabel("Capacity")
        cap_lbl.setProperty("class", "field_label")
        header_layout.addWidget(cap_lbl)

        self.total_size_spin = QSpinBox()
        self.total_size_spin.setRange(50, 100000)
        self.total_size_spin.setValue(self.memory_manager.total_size)
        self.total_size_spin.setSingleStep(50)
        self.total_size_spin.setSuffix(" u")
        header_layout.addWidget(self.total_size_spin)

        apply_size_btn = QPushButton("Set Capacity")
        apply_size_btn.setProperty("class", "btn_secondary")
        apply_size_btn.clicked.connect(self._apply_new_total_size)
        header_layout.addWidget(apply_size_btn)

        self.content_layout.addWidget(header_frame)

    def _create_stat_cards(self) -> None:
        self.card_total = StatCard("Total Memory", "1000 u", "Capacity")
        self.card_allocated = StatCard("Allocated", "0 u", "0% used")
        self.card_free = StatCard("Free Memory", "1000 u", "100% open")
        self.card_free_blocks = StatCard("Free Holes", "1", "Segments")
        self.card_largest_block = StatCard("Largest Hole", "1000 u", "Max block")
        self.card_ext_frag = StatCard("Ext. Frag", "None", "Contiguous")

        strip = TelemetryStrip([
            self.card_total,
            self.card_allocated,
            self.card_free,
            self.card_free_blocks,
            self.card_largest_block,
            self.card_ext_frag,
        ])
        self.content_layout.addWidget(strip)

    def _create_memory_map_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "content_card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        top_row = QHBoxLayout()
        map_title = QLabel("Physical Memory Partition Map")
        map_title.setProperty("class", "section_title")
        top_row.addWidget(map_title)
        top_row.addStretch()

        legend_label = QLabel("Click any partition to select  |  Dashed segments indicate free holes")
        legend_label.setProperty("class", "muted_text")
        top_row.addWidget(legend_label)
        layout.addLayout(top_row)

        self.memory_map = MemoryMapWidget(self)
        self.memory_map.setMinimumHeight(134)
        self.memory_map.block_selected.connect(self._on_map_block_selected)
        layout.addWidget(self.memory_map)

        self.content_layout.addWidget(card)

    def _create_allocation_controls(self) -> None:
        card = QFrame()
        card.setProperty("class", "content_card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 14)
        layout.setSpacing(10)

        row1 = QHBoxLayout()
        row1.setSpacing(8)

        lbl_id = QLabel("ID")
        lbl_id.setProperty("class", "field_label")
        row1.addWidget(lbl_id)
        self.id_input = QLineEdit("A")
        self.id_input.setFixedWidth(54)
        row1.addWidget(self.id_input)

        lbl_name = QLabel("Name")
        lbl_name.setProperty("class", "field_label")
        row1.addWidget(lbl_name)
        self.name_input = QLineEdit("Process-A")
        self.name_input.setFixedWidth(108)
        row1.addWidget(self.name_input)

        lbl_size = QLabel("Size")
        lbl_size.setProperty("class", "field_label")
        row1.addWidget(lbl_size)
        self.size_spin = QSpinBox()
        self.size_spin.setRange(1, 10000)
        self.size_spin.setValue(100)
        self.size_spin.setSuffix(" u")
        self.size_spin.setFixedWidth(86)
        row1.addWidget(self.size_spin)

        lbl_strat = QLabel("Strategy")
        lbl_strat.setProperty("class", "field_label")
        row1.addWidget(lbl_strat)
        self.strategy_combo = QComboBox()
        self.strategy_combo.addItems(["First-Fit", "Best-Fit", "Worst-Fit"])
        self.strategy_combo.setMinimumWidth(104)
        row1.addWidget(self.strategy_combo)

        lbl_proc = QLabel("Link PCB")
        lbl_proc.setProperty("class", "field_label")
        row1.addWidget(lbl_proc)
        self.process_combo = QComboBox()
        self.process_combo.addItem("None", None)
        self.process_combo.setMinimumWidth(100)
        row1.addWidget(self.process_combo)

        row1.addStretch()
        layout.addLayout(row1)

        div = QFrame()
        div.setProperty("class", "hairline_h")
        layout.addWidget(div)

        action_row = QHBoxLayout()
        action_row.setSpacing(8)

        self.btn_allocate = QPushButton("Allocate")
        self.btn_allocate.setProperty("class", "btn_primary")
        self.btn_allocate.setIconSize(QSize(14, 14))
        self.btn_allocate.clicked.connect(self._on_allocate_clicked)
        action_row.addWidget(self.btn_allocate)

        self.btn_deallocate = QPushButton("Free Selected")
        self.btn_deallocate.setProperty("class", "btn_secondary")
        self.btn_deallocate.clicked.connect(self._on_deallocate_clicked)
        action_row.addWidget(self.btn_deallocate)

        self.btn_demo = QPushButton("Load Demo (SRS 7.1)")
        self.btn_demo.setProperty("class", "btn_secondary")
        self.btn_demo.clicked.connect(self._on_load_demonstration)
        action_row.addWidget(self.btn_demo)

        self.btn_compare = QPushButton("Compare Strategies")
        self.btn_compare.setProperty("class", "btn_secondary")
        self.btn_compare.clicked.connect(self._on_compare_strategies)
        action_row.addWidget(self.btn_compare)

        action_row.addStretch()

        self.btn_reset = QPushButton("Reset Memory")
        self.btn_reset.setProperty("class", "btn_ghost")
        self.btn_reset.setIconSize(QSize(14, 14))
        self.btn_reset.clicked.connect(self._on_reset_clicked)
        action_row.addWidget(self.btn_reset)

        layout.addLayout(action_row)

        self.status_banner = QLabel("")
        self.status_banner.setProperty("class", "status_banner")
        self.status_banner.setProperty("status", "")
        self.status_banner.setWordWrap(True)
        self.status_banner.setVisible(False)
        layout.addWidget(self.status_banner)

        self.content_layout.addWidget(card)

    def _create_tables_section(self) -> None:
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        alloc_card = QFrame()
        alloc_card.setProperty("class", "content_card")
        alloc_card.setMinimumWidth(320)
        alloc_layout = QVBoxLayout(alloc_card)
        alloc_layout.setContentsMargins(14, 12, 14, 14)
        alloc_layout.setSpacing(8)

        alloc_title = QLabel("Active Memory Allocations")
        alloc_title.setProperty("class", "section_title")
        alloc_layout.addWidget(alloc_title)

        self.alloc_table = SmoothTableWidget(0, 6)
        self.alloc_table.setHorizontalHeaderLabels(["ID", "Name", "Start", "End", "Size", "Action"])
        self.alloc_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.alloc_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.alloc_table.verticalHeader().setVisible(False)
        self.alloc_table.verticalHeader().setDefaultSectionSize(38)
        self.alloc_table.setAlternatingRowColors(True)
        self.alloc_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.alloc_table.itemSelectionChanged.connect(self._on_alloc_table_selection)
        self.alloc_table.setMinimumHeight(210)
        self.alloc_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        alloc_layout.addWidget(self.alloc_table)
        splitter.addWidget(alloc_card)

        history_card = QFrame()
        history_card.setProperty("class", "content_card")
        history_card.setMinimumWidth(300)
        history_layout = QVBoxLayout(history_card)
        history_layout.setContentsMargins(14, 12, 14, 14)
        history_layout.setSpacing(8)

        history_title = QLabel("Operation History")
        history_title.setProperty("class", "section_title")
        history_layout.addWidget(history_title)

        self.history_table = SmoothTableWidget(0, 6)
        self.history_table.setHorizontalHeaderLabels(["Step", "Action", "ID", "Size", "Strategy", "Status"])
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.history_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setMinimumHeight(210)
        self.history_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        history_layout.addWidget(self.history_table)
        splitter.addWidget(history_card)

        splitter.setStretchFactor(0, 54)
        splitter.setStretchFactor(1, 46)
        self.content_layout.addWidget(splitter)

    def _create_educational_note(self) -> None:
        note_card = QFrame()
        note_card.setProperty("class", "accent_callout")
        layout = QVBoxLayout(note_card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(4)

        t = QLabel("Fragmentation & Coalescing Note")
        t.setProperty("class", "section_title")
        t.setWordWrap(True)
        layout.addWidget(t)

        msg = QLabel(
            "Variable partitioning allocates exact block sizes (0 internal fragmentation). External fragmentation occurs "
            "when total free space suffices for a request but no single contiguous hole is large enough; deallocation "
            "automatically coalesces adjacent free blocks."
        )
        msg.setProperty("class", "muted_text")
        msg.setWordWrap(True)
        layout.addWidget(msg)

        self.content_layout.addWidget(note_card)

    def _sync_theme_icons(self, *_args: object) -> None:
        t = self._theme_mgr.tokens
        self.btn_allocate.setIcon(render_icon("plus", t["surface"], 14))
        self.btn_reset.setIcon(render_icon("reset", t["text_secondary"], 14))

    def refresh(self) -> None:
        """Synchronize UI with current MemoryManager and ProcessManager state."""
        self._update_process_dropdown()
        stats = self.memory_manager.get_statistics()

        self.card_total.set_value(f"{stats.total_memory} u")
        self.card_allocated.set_value(f"{stats.total_allocated} u")
        self.card_allocated.set_subtitle(f"{stats.memory_utilization:.1f}% used")
        self.card_free.set_value(f"{stats.total_free} u")
        self.card_free.set_subtitle(f"{stats.free_memory_percentage:.1f}% free")
        self.card_free_blocks.set_value(str(stats.free_block_count))
        self.card_largest_block.set_value(f"{stats.largest_free_block} u")

        if stats.external_fragmentation:
            self.card_ext_frag.set_value("Detected")
            self.card_ext_frag.set_subtitle("Fragmented")
        else:
            self.card_ext_frag.set_value("None")
            self.card_ext_frag.set_subtitle("Contiguous")

        self.memory_map.set_data(self.memory_manager.blocks, self.memory_manager.total_size)

        allocated_blocks = self.memory_manager.get_allocated_blocks()
        self.alloc_table.setRowCount(len(allocated_blocks))
        for row, block in enumerate(allocated_blocks):
            self.alloc_table.setItem(row, 0, QTableWidgetItem(block.allocation_id or ""))
            self.alloc_table.setItem(row, 1, QTableWidgetItem(block.name or ""))
            self.alloc_table.setItem(row, 2, QTableWidgetItem(str(block.start_address)))
            self.alloc_table.setItem(row, 3, QTableWidgetItem(str(block.end_address)))
            self.alloc_table.setItem(row, 4, QTableWidgetItem(f"{block.size} u"))

            free_btn = QPushButton("Free")
            free_btn.setProperty("class", "btn_action")
            free_btn.setMinimumHeight(26)
            if hasattr(free_btn, "sizeHint"):
                free_btn.setMinimumWidth(free_btn.sizeHint().width() + 6)
            alloc_id = block.allocation_id
            free_btn.clicked.connect(lambda _c=False, a_id=alloc_id: self._deallocate_by_id(a_id))
            self.alloc_table.setCellWidget(row, 5, free_btn)

        tokens = self._theme_mgr.tokens
        history = self.memory_manager.history
        self.history_table.setRowCount(len(history))
        for row, op in enumerate(reversed(history)):
            self.history_table.setItem(row, 0, QTableWidgetItem(f"#{op.step}"))
            self.history_table.setItem(row, 1, QTableWidgetItem(op.operation_type))
            self.history_table.setItem(row, 2, QTableWidgetItem(op.allocation_id))
            self.history_table.setItem(row, 3, QTableWidgetItem(f"{op.size} u" if op.size > 0 else "—"))
            self.history_table.setItem(row, 4, QTableWidgetItem(op.strategy or "—"))
            status_item = QTableWidgetItem("Success" if op.success else "Failed")
            status_item.setForeground(QColor(tokens["success"] if op.success else tokens["error"]))
            self.history_table.setItem(row, 5, status_item)

    def _update_process_dropdown(self) -> None:
        current_data = self.process_combo.currentData()
        self.process_combo.clear()
        self.process_combo.addItem("None", None)
        if self.process_manager is not None:
            for p in self.process_manager.get_all_processes():
                self.process_combo.addItem(f"PID {p.pid} ({p.name})", p.pid)
        idx = self.process_combo.findData(current_data)
        if idx >= 0:
            self.process_combo.setCurrentIndex(idx)

    def _show_message(self, text: str, is_error: bool = False) -> None:
        self.status_banner.setText(text)
        self.status_banner.setProperty("status", "error" if is_error else "safe")
        _polish(self.status_banner)
        self.status_banner.setVisible(True)

    def _on_allocate_clicked(self) -> None:
        alloc_id = self.id_input.text().strip()
        name = self.name_input.text().strip()
        size = self.size_spin.value()
        strategy_str = self.strategy_combo.currentText()
        strategy = AllocationStrategy.from_string(strategy_str)
        proc_id = self.process_combo.currentData()

        if not alloc_id:
            self._show_message("Allocation ID cannot be empty.", is_error=True)
            return

        try:
            block = self.memory_manager.allocate(
                allocation_id=alloc_id,
                size=size,
                strategy=strategy,
                name=name,
                process_id=proc_id,
            )
            self._show_message(f"Allocated '{alloc_id}' ({size} u) at [{block.start_address}, {block.end_address}) via {strategy.value}.")

            if len(alloc_id) == 1 and alloc_id.isalpha():
                self._next_id_char = ord(alloc_id.upper()) + 1
                next_letter = chr(self._next_id_char) if self._next_id_char <= ord("Z") else f"P{self._next_id_char}"
                self.id_input.setText(next_letter)
                self.name_input.setText(f"Process-{next_letter}")

            self.refresh()
        except MemoryAllocationError as e:
            self._show_message(str(e), is_error=True)
            self.refresh()
        except Exception as e:
            self._show_message(f"Error: {e}", is_error=True)
            self.refresh()

    def _on_deallocate_clicked(self) -> None:
        selected_rows = self.alloc_table.selectedItems()
        if not selected_rows:
            alloc_id = self.memory_map._selected_id
            if alloc_id:
                self._deallocate_by_id(alloc_id)
                return
            self._show_message("Select an allocation from the table or memory map to deallocate.", is_error=True)
            return

        row = selected_rows[0].row()
        alloc_id = self.alloc_table.item(row, 0).text()
        self._deallocate_by_id(alloc_id)

    def _deallocate_by_id(self, alloc_id: Optional[str]) -> None:
        if not alloc_id:
            return
        try:
            released = self.memory_manager.deallocate(alloc_id)
            self._show_message(f"Deallocated '{alloc_id}' ({released.size} u). Adjacent free holes coalesced.")
            self.memory_map.set_selected_id(None)
            self.refresh()
        except Exception as e:
            self._show_message(f"Deallocation failed: {e}", is_error=True)
            self.refresh()

    def _on_reset_clicked(self) -> None:
        self.memory_manager.reset()
        self._next_id_char = ord("A")
        self.id_input.setText("A")
        self.name_input.setText("Process-A")
        self._show_message("Memory simulation reset to clean initial state.")
        self.refresh()

    def _apply_new_total_size(self) -> None:
        new_size = self.total_size_spin.value()
        if new_size == self.memory_manager.total_size:
            return

        allocated = self.memory_manager.get_allocated_blocks()
        if allocated:
            ret = QMessageBox.question(
                self,
                "Confirm Capacity Change",
                f"Changing memory capacity from {self.memory_manager.total_size} to {new_size} units will reset active allocations. Continue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if ret != QMessageBox.StandardButton.Yes:
                self.total_size_spin.setValue(self.memory_manager.total_size)
                return

        self.memory_manager.reset(new_total_size=new_size)
        self._show_message(f"Memory capacity updated to {new_size} units.")
        self.refresh()

    def _on_load_demonstration(self) -> None:
        """Run the SRS demonstration test case (A=100, B=200, C=150, deallocate B, ext frag check)."""
        self.memory_manager.reset(1000)
        self.total_size_spin.setValue(1000)

        self.memory_manager.allocate("A", 100, AllocationStrategy.FIRST_FIT, "Alloc-A")
        self.memory_manager.allocate("B", 200, AllocationStrategy.FIRST_FIT, "Alloc-B")
        self.memory_manager.allocate("C", 150, AllocationStrategy.FIRST_FIT, "Alloc-C")
        self.memory_manager.deallocate("B")

        self.id_input.setText("D")
        self.name_input.setText("Process-D")
        self.size_spin.setValue(300)

        self._show_message(
            "Demonstration loaded: A (100 u), B (200 u), C (150 u) -> Deallocated B. "
            "Free memory is 750 u (holes: 200 u and 550 u). Ready to test 300 u allocation."
        )
        self.refresh()

    def _on_compare_strategies(self) -> None:
        dialog = CompareStrategiesDialog(self.memory_manager, self)
        dialog.exec()

    def _on_map_block_selected(self, alloc_id: str) -> None:
        if not alloc_id:
            self.alloc_table.clearSelection()
            return
        for row in range(self.alloc_table.rowCount()):
            item = self.alloc_table.item(row, 0)
            if item and item.text() == alloc_id:
                self.alloc_table.selectRow(row)
                break

    def _on_alloc_table_selection(self) -> None:
        selected_items = self.alloc_table.selectedItems()
        if selected_items:
            row = selected_items[0].row()
            alloc_id = self.alloc_table.item(row, 0).text()
            self.memory_map.set_selected_id(alloc_id)
        else:
            self.memory_map.set_selected_id(None)
