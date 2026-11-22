"""Contiguous Memory Management page for PRIME OS."""

from typing import List, Optional, Dict
from core.memory.memory_block import MemoryBlock
from core.memory.allocation_strategy import AllocationStrategy
from core.memory.allocation import (
    AllocationRequest, AllocationOperation, MemoryAllocationError,
    InsufficientMemoryError, ExternalFragmentationError, StrategyComparisonResult
)
from core.memory.memory_manager import MemoryManager
from core.process.process_manager import ProcessManager
from ui.components.stat_card import StatCard
from ui.components.memory_map import MemoryMapWidget
from ui.components.smooth_table import SmoothTableWidget
from ui.qt_compat import (
    Qt, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton, QFrame,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QLineEdit,
    QSpinBox, QFormLayout, QMessageBox, QComboBox, QScrollArea, QSizePolicy, QColor
)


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
        title.setStyleSheet("font-size: 16px; font-weight: 700;")
        layout.addWidget(title)

        desc = QLabel(
            "Each strategy is evaluated against an independent clone of the current memory layout with identical "
            "allocation requests. The active simulator state is completely preserved."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #64748B; font-size: 12px;")
        layout.addWidget(desc)

        # Workload input
        workload_frame = QFrame()
        workload_frame.setStyleSheet("background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px; padding: 10px;")
        workload_layout = QHBoxLayout(workload_frame)
        workload_layout.addWidget(QLabel("Test Allocation Sizes (comma-separated):"))
        self.sizes_input = QLineEdit("150, 280, 100, 220")
        workload_layout.addWidget(self.sizes_input)
        run_btn = QPushButton("Run Comparison")
        run_btn.setProperty("class", "btn_primary")
        run_btn.clicked.connect(self._run_comparison)
        workload_layout.addWidget(run_btn)
        layout.addWidget(workload_frame)

        # Results container (3 columns)
        self.cards_layout = QHBoxLayout()
        self.cards_layout.setSpacing(12)
        layout.addLayout(self.cards_layout)

        close_row = QHBoxLayout()
        close_row.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setProperty("class", "btn_secondary")
        close_btn.clicked.connect(self.accept)
        close_row.addWidget(close_btn)
        layout.addLayout(close_row)

        self._run_comparison()

    def _run_comparison(self) -> None:
        # Clear previous cards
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
        card.setStyleSheet("background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; padding: 12px;")
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(8)

        st_title = QLabel(res.strategy.value)
        st_title.setStyleSheet("font-size: 15px; font-weight: 700; color: #4F46E5;")
        card_layout.addWidget(st_title)

        succ_count = len(res.succeeded_requests)
        succ_label = QLabel(f"Allocated: {succ_count} / {total_reqs} requests")
        succ_label.setStyleSheet("font-weight: 600; font-size: 12px; color: #10B981;" if succ_count == total_reqs else "font-weight: 600; font-size: 12px; color: #F59E0B;")
        card_layout.addWidget(succ_label)

        stats_text = (
            f"• Succeeded: {', '.join(res.succeeded_requests) if res.succeeded_requests else 'None'}\n"
            f"• Failed: {', '.join(res.failed_requests) if res.failed_requests else 'None'}\n"
            f"• Final Allocated: {res.final_allocated} units\n"
            f"• Final Free Memory: {res.final_free} units\n"
            f"• Free Blocks: {res.free_block_count}\n"
            f"• Largest Free Block: {res.largest_free_block} units\n"
            f"• External Frag: {'Detected' if res.external_fragmentation else 'None'}"
        )
        stats_label = QLabel(stats_text)
        stats_label.setStyleSheet("color: #475569; font-size: 11px; line-height: 1.4;")
        card_layout.addWidget(stats_label)

        # Mini map preview
        mini_map = MemoryMapWidget()
        mini_map.setFixedHeight(80)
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
    """Contiguous Memory Management page for PRIME OS."""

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
        self._setup_ui()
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
        self.content_layout.setContentsMargins(20, 16, 20, 24)
        self.content_layout.setSpacing(16)

        # 1. Page Header & Memory Configuration
        self._create_header_and_config()

        # 2. Key Metrics StatCards
        self._create_stat_cards()

        # 3. Dynamic Memory Map Visualization
        self._create_memory_map_card()

        # 4. Allocation Controls Panel
        self._create_allocation_controls()

        # 5. Dual Data Tables (Active Allocations & Operation History)
        self._create_tables_section()

        # 6. Educational Note
        self._create_educational_note()

        self.scroll_area.setWidget(content)
        outer_layout.addWidget(self.scroll_area)

    def _create_header_and_config(self) -> None:
        header_frame = QFrame()
        header_frame.setProperty("class", "card")
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(16, 14, 16, 14)
        header_layout.setSpacing(16)

        text_vbox = QVBoxLayout()
        title = QLabel("Contiguous Memory Management")
        title.setStyleSheet("font-size: 18px; font-weight: 700;")
        desc = QLabel("Dynamic variable-partition allocation, coalescing, and external fragmentation analysis.")
        desc.setStyleSheet("color: #64748B; font-size: 12px;")
        desc.setWordWrap(True)
        desc.setMinimumWidth(50)
        text_vbox.addWidget(title)
        text_vbox.addWidget(desc)
        header_layout.addLayout(text_vbox, stretch=1)

        # Memory configuration controls
        config_box = QHBoxLayout()
        config_box.setSpacing(8)
        config_box.addWidget(QLabel("Physical Memory:"))
        self.total_size_spin = QSpinBox()
        self.total_size_spin.setRange(50, 100000)
        self.total_size_spin.setValue(self.memory_manager.total_size)
        self.total_size_spin.setSingleStep(50)
        self.total_size_spin.setSuffix(" units")
        config_box.addWidget(self.total_size_spin)

        apply_size_btn = QPushButton("Set Capacity")
        apply_size_btn.setProperty("class", "btn_secondary")
        apply_size_btn.clicked.connect(self._apply_new_total_size)
        config_box.addWidget(apply_size_btn)

        header_layout.addLayout(config_box)
        self.content_layout.addWidget(header_frame)

    def _create_stat_cards(self) -> None:
        cards_grid = QGridLayout()
        cards_grid.setSpacing(12)
        cards_grid.setContentsMargins(0, 0, 0, 0)

        self.card_total = StatCard("TOTAL MEMORY", "1000 u", "Physical capacity", "#4F46E5")
        self.card_allocated = StatCard("ALLOCATED", "0 u", "0% utilization", "#0EA5E9")
        self.card_free = StatCard("FREE MEMORY", "1000 u", "100% available", "#10B981")
        self.card_free_blocks = StatCard("FREE BLOCKS", "1", "Continuous regions", "#8B5CF6")
        self.card_largest_block = StatCard("LARGEST FREE", "1000 u", "Max single request", "#F59E0B")
        self.card_ext_frag = StatCard("EXTERNAL FRAG", "None", "0% fragmented", "#10B981")

        cards_grid.addWidget(self.card_total, 0, 0)
        cards_grid.addWidget(self.card_allocated, 0, 1)
        cards_grid.addWidget(self.card_free, 0, 2)
        cards_grid.addWidget(self.card_free_blocks, 1, 0)
        cards_grid.addWidget(self.card_largest_block, 1, 1)
        cards_grid.addWidget(self.card_ext_frag, 1, 2)

        self.content_layout.addLayout(cards_grid)

    def _create_memory_map_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        top_row = QHBoxLayout()
        map_title = QLabel("Physical Memory Partition Map")
        map_title.setStyleSheet("font-size: 14px; font-weight: 700;")
        top_row.addWidget(map_title)

        top_row.addStretch()

        legend_label = QLabel("Legend: [Color] Allocated Region  |  [Gray/Dashed] Free Region  |  Click block to select")
        legend_label.setStyleSheet("color: #64748B; font-size: 11px;")
        legend_label.setWordWrap(True)
        top_row.addWidget(legend_label)
        layout.addLayout(top_row)

        self.memory_map = MemoryMapWidget(self)
        self.memory_map.block_selected.connect(self._on_map_block_selected)
        layout.addWidget(self.memory_map)

        self.content_layout.addWidget(card)

    def _create_allocation_controls(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        title = QLabel("Memory Allocation Controls")
        title.setStyleSheet("font-size: 14px; font-weight: 700;")
        layout.addWidget(title)

        # Row 1: Target Process & Size Inputs
        row1 = QHBoxLayout()
        row1.setSpacing(12)

        row1.addWidget(QLabel("Allocation ID:"))
        self.id_input = QLineEdit("A")
        self.id_input.setFixedWidth(55)
        row1.addWidget(self.id_input)

        row1.addWidget(QLabel("Name:"))
        self.name_input = QLineEdit("Process-A")
        self.name_input.setFixedWidth(100)
        row1.addWidget(self.name_input)

        row1.addWidget(QLabel("Size:"))
        self.size_spin = QSpinBox()
        self.size_spin.setRange(1, 10000)
        self.size_spin.setValue(100)
        self.size_spin.setSuffix(" u")
        self.size_spin.setFixedWidth(85)
        row1.addWidget(self.size_spin)

        row1.addStretch()
        layout.addLayout(row1)

        # Row 2: Allocation Strategy & PCB Link
        row2 = QHBoxLayout()
        row2.setSpacing(12)

        row2.addWidget(QLabel("Strategy:"))
        self.strategy_combo = QComboBox()
        self.strategy_combo.addItems(["First-Fit", "Best-Fit", "Worst-Fit"])
        self.strategy_combo.setFixedWidth(115)
        row2.addWidget(self.strategy_combo)

        row2.addWidget(QLabel("Link Process:"))
        self.process_combo = QComboBox()
        self.process_combo.addItem("None", None)
        self.process_combo.setFixedWidth(115)
        row2.addWidget(self.process_combo)

        row2.addStretch()
        layout.addLayout(row2)

        # Row 3: Primary Allocation Actions
        action_row1 = QHBoxLayout()
        action_row1.setSpacing(10)

        self.btn_allocate = QPushButton("➕ Allocate")
        self.btn_allocate.setProperty("class", "btn_primary")
        self.btn_allocate.clicked.connect(self._on_allocate_clicked)
        action_row1.addWidget(self.btn_allocate)

        self.btn_deallocate = QPushButton("➖ Free Selected")
        self.btn_deallocate.setProperty("class", "btn_secondary")
        self.btn_deallocate.clicked.connect(self._on_deallocate_clicked)
        action_row1.addWidget(self.btn_deallocate)

        self.btn_reset = QPushButton("↺ Reset Memory")
        self.btn_reset.setProperty("class", "btn_secondary")
        self.btn_reset.clicked.connect(self._on_reset_clicked)
        action_row1.addWidget(self.btn_reset)

        action_row1.addStretch()
        layout.addLayout(action_row1)

        # Status notification banner
        self.status_banner = QLabel("")
        self.status_banner.setStyleSheet("font-size: 12px; font-weight: 600; padding: 4px 8px; border-radius: 4px;")
        self.status_banner.setWordWrap(True)
        self.status_banner.setVisible(False)
        layout.addWidget(self.status_banner)

        # Row 4: Presets & Placement Analysis
        action_row2 = QHBoxLayout()
        action_row2.setSpacing(10)

        self.btn_demo = QPushButton("⚡ Load Demonstration (SRS 7.1)")
        self.btn_demo.setProperty("class", "btn_secondary")
        self.btn_demo.clicked.connect(self._on_load_demonstration)
        action_row2.addWidget(self.btn_demo)

        self.btn_compare = QPushButton("⚖ Compare Placement Strategies")
        self.btn_compare.setProperty("class", "btn_secondary")
        self.btn_compare.clicked.connect(self._on_compare_strategies)
        action_row2.addWidget(self.btn_compare)

        action_row2.addStretch()
        layout.addLayout(action_row2)
        self.content_layout.addWidget(card)

    def _create_tables_section(self) -> None:
        tables_row = QHBoxLayout()
        tables_row.setSpacing(16)

        # Table 1: Active Allocations
        alloc_card = QFrame()
        alloc_card.setProperty("class", "card")
        alloc_layout = QVBoxLayout(alloc_card)
        alloc_layout.setContentsMargins(14, 12, 14, 12)
        alloc_layout.setSpacing(8)

        alloc_title = QLabel("Active Memory Allocations")
        alloc_title.setStyleSheet("font-size: 14px; font-weight: 700;")
        alloc_layout.addWidget(alloc_title)

        self.alloc_table = SmoothTableWidget(0, 6)
        self.alloc_table.setHorizontalHeaderLabels(["ID", "Name", "Start", "End", "Size", "Action"])
        self.alloc_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.alloc_table.verticalHeader().setVisible(False)
        self.alloc_table.setAlternatingRowColors(True)
        self.alloc_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.alloc_table.itemSelectionChanged.connect(self._on_alloc_table_selection)
        self.alloc_table.setMinimumHeight(220)
        self.alloc_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        alloc_layout.addWidget(self.alloc_table)
        tables_row.addWidget(alloc_card, stretch=1)

        # Table 2: Operations History
        history_card = QFrame()
        history_card.setProperty("class", "card")
        history_layout = QVBoxLayout(history_card)
        history_layout.setContentsMargins(14, 12, 14, 12)
        history_layout.setSpacing(8)

        history_title = QLabel("Allocation Operation History")
        history_title.setStyleSheet("font-size: 14px; font-weight: 700;")
        history_layout.addWidget(history_title)

        self.history_table = SmoothTableWidget(0, 6)
        self.history_table.setHorizontalHeaderLabels(["Step", "Action", "ID", "Size", "Strategy", "Status"])
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setMinimumHeight(220)
        self.history_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        history_layout.addWidget(self.history_table)
        tables_row.addWidget(history_card, stretch=1)

        self.content_layout.addLayout(tables_row)

    def _create_educational_note(self) -> None:
        note_card = QFrame()
        note_card.setStyleSheet("background: #F8FAFC; border-left: 4px solid #4F46E5; border-radius: 4px; padding: 12px;")
        layout = QVBoxLayout(note_card)
        layout.setSpacing(4)

        t = QLabel("Operating System Concept: Contiguous Memory & Fragmentation")
        t.setStyleSheet("font-size: 13px; font-weight: 700; color: #1E293B;")
        t.setWordWrap(True)
        layout.addWidget(t)

        msg = QLabel(
            "• Variable Partitioning: Memory blocks are dynamically sliced to match the exact requested size. "
            "Therefore, internal fragmentation is 0 by definition.\n"
            "• External Fragmentation: Arises when total free memory across non-contiguous holes is sufficient for a request, "
            "but no single contiguous hole is large enough. Coalescing merges adjacent holes upon deallocation to alleviate fragmentation."
        )
        msg.setStyleSheet("color: #475569; font-size: 11px; line-height: 1.4;")
        msg.setWordWrap(True)
        layout.addWidget(msg)

        self.content_layout.addWidget(note_card)

    def refresh(self) -> None:
        """Synchronize UI with current MemoryManager and ProcessManager state."""
        # 1. Update Process selector if ProcessManager is present
        self._update_process_dropdown()

        # 2. Get current stats
        stats = self.memory_manager.get_statistics()

        # 3. Update StatCards
        self.card_total.set_value(f"{stats.total_memory} u")
        self.card_allocated.set_value(f"{stats.total_allocated} u")
        self.card_allocated.set_subtitle(f"{stats.memory_utilization:.1f}% used")
        self.card_free.set_value(f"{stats.total_free} u")
        self.card_free.set_subtitle(f"{stats.free_memory_percentage:.1f}% free")
        self.card_free_blocks.set_value(str(stats.free_block_count))
        self.card_largest_block.set_value(f"{stats.largest_free_block} u")

        if stats.external_fragmentation:
            self.card_ext_frag.set_value("Detected")
            self.card_ext_frag.set_subtitle("Memory is fragmented")
        else:
            self.card_ext_frag.set_value("None")
            self.card_ext_frag.set_subtitle("Contiguous available")

        # 4. Update Memory Map
        self.memory_map.set_data(self.memory_manager.blocks, self.memory_manager.total_size)

        # 5. Update Active Allocations Table
        allocated_blocks = self.memory_manager.get_allocated_blocks()
        self.alloc_table.setRowCount(len(allocated_blocks))
        for row, block in enumerate(allocated_blocks):
            self.alloc_table.setItem(row, 0, QTableWidgetItem(block.allocation_id or ""))
            self.alloc_table.setItem(row, 1, QTableWidgetItem(block.name or ""))
            self.alloc_table.setItem(row, 2, QTableWidgetItem(str(block.start_address)))
            self.alloc_table.setItem(row, 3, QTableWidgetItem(str(block.end_address)))
            self.alloc_table.setItem(row, 4, QTableWidgetItem(f"{block.size} u"))

            free_btn = QPushButton("Free")
            free_btn.setProperty("class", "btn_secondary")
            free_btn.setFixedHeight(24)
            alloc_id = block.allocation_id
            free_btn.clicked.connect(lambda _, a_id=alloc_id: self._deallocate_by_id(a_id))
            self.alloc_table.setCellWidget(row, 5, free_btn)

        # 6. Update History Table
        history = self.memory_manager.history
        self.history_table.setRowCount(len(history))
        for row, op in enumerate(reversed(history)):
            self.history_table.setItem(row, 0, QTableWidgetItem(f"#{op.step}"))
            self.history_table.setItem(row, 1, QTableWidgetItem(op.operation_type))
            self.history_table.setItem(row, 2, QTableWidgetItem(op.allocation_id))
            self.history_table.setItem(row, 3, QTableWidgetItem(f"{op.size} u" if op.size > 0 else "—"))
            self.history_table.setItem(row, 4, QTableWidgetItem(op.strategy or "—"))
            status_item = QTableWidgetItem("✓ Success" if op.success else "✗ Failed")
            status_item.setForeground(QColor("#10B981" if op.success else "#EF4444"))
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
        if is_error:
            self.status_banner.setStyleSheet("color: #EF4444; background: #FEE2E2; border: 1px solid #FCA5A5; padding: 4px 8px; border-radius: 4px;")
        else:
            self.status_banner.setStyleSheet("color: #10B981; background: #D1FAE5; border: 1px solid #6EE7B7; padding: 4px 8px; border-radius: 4px;")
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
            self._show_message(f"Allocated '{alloc_id}' ({size} u) at address [{block.start_address}, {block.end_address}) using {strategy.value}.")

            # Advance default ID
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
        # Check selection in alloc table
        selected_rows = self.alloc_table.selectedItems()
        if not selected_rows:
            # Check selected block in memory map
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

        # Allocate A, B, C
        self.memory_manager.allocate("A", 100, AllocationStrategy.FIRST_FIT, "Alloc-A")
        self.memory_manager.allocate("B", 200, AllocationStrategy.FIRST_FIT, "Alloc-B")
        self.memory_manager.allocate("C", 150, AllocationStrategy.FIRST_FIT, "Alloc-C")

        # Deallocate B to create a hole between A and C
        self.memory_manager.deallocate("B")

        # Set up next inputs for demonstrating external fragmentation
        self.id_input.setText("D")
        self.name_input.setText("Process-D")
        self.size_spin.setValue(300)

        self._show_message(
            "Demonstration loaded: Initial 1000 u -> Allocated A (100 u), B (200 u), C (150 u) -> Deallocated B. "
            "Free memory is 750 u (holes: 200 u and 550 u). Try allocating 300 u to verify allocation behavior."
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
