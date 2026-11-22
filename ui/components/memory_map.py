"""Linear Contiguous Memory Map visualization widget for PRIME OS."""

from typing import List, Optional
from core.memory.memory_block import MemoryBlock
from ui.qt_compat import (
    QWidget, Qt, QPainter, QColor, QPen, QBrush, QFont, QSizePolicy, Signal
)
from ui.themes.theme_manager import ThemeManager


class MemoryMapWidget(QWidget):
    """Vector-rendered interactive contiguous memory partition map."""

    block_selected = Signal(str)  # Emits allocation_id on click

    PALETTE = [
        "#4F46E5",  # Indigo
        "#0EA5E9",  # Sky
        "#10B981",  # Emerald
        "#F59E0B",  # Amber
        "#8B5CF6",  # Violet
        "#EC4899",  # Pink
        "#F43F5E",  # Rose
        "#14B8A6",  # Teal
        "#3B82F6",  # Blue
        "#EAB308",  # Yellow
    ]

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(120)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._blocks: List[MemoryBlock] = []
        self._total_size: int = 1000
        self._selected_id: Optional[str] = None
        self._theme_mgr = ThemeManager.get_instance()

    def set_data(
        self,
        blocks: List[MemoryBlock],
        total_size: int,
        selected_id: Optional[str] = None
    ) -> None:
        """Update memory blocks and trigger redraw."""
        self._blocks = list(blocks)
        self._total_size = total_size if total_size > 0 else 1000
        self._selected_id = selected_id
        self.update()

    def set_selected_id(self, alloc_id: Optional[str]) -> None:
        """Update highlighted allocation block."""
        self._selected_id = alloc_id
        self.update()

    def mousePressEvent(self, event: object) -> None:
        """Detect clicked memory block and emit block_selected signal."""
        if not hasattr(event, "position") and not hasattr(event, "pos"):
            return

        click_x = event.position().x() if hasattr(event, "position") else event.pos().x()
        click_y = event.position().y() if hasattr(event, "position") else event.pos().y()

        w = self.width()
        pad_x = 20
        bar_y = 24
        bar_h = 56
        bar_w = w - (2 * pad_x)

        if bar_w <= 0 or self._total_size <= 0:
            return

        if not (bar_y <= click_y <= bar_y + bar_h):
            return

        scale = bar_w / float(self._total_size)
        for block in self._blocks:
            bx = pad_x + int(block.start_address * scale)
            bw = max(6, int(block.size * scale))
            if bx <= click_x <= bx + bw:
                if block.is_allocated and block.allocation_id:
                    self._selected_id = block.allocation_id
                    self.block_selected.emit(block.allocation_id)
                else:
                    self._selected_id = None
                    self.block_selected.emit("")
                self.update()
                break

    def paintEvent(self, event: object) -> None:
        """Render contiguous memory blocks, address ticks, and labels."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        is_dark = self._theme_mgr.is_dark

        # Card container background
        bg_card = QColor("#1E293B" if is_dark else "#FFFFFF")
        border_card = QColor("#334155" if is_dark else "#E2E8F0")
        text_primary = QColor("#F8FAFC" if is_dark else "#0F172A")
        text_secondary = QColor("#94A3B8" if is_dark else "#64748B")

        painter.setPen(QPen(border_card, 1))
        painter.setBrush(QBrush(bg_card))
        painter.drawRoundedRect(1, 1, w - 2, h - 2, 8, 8)

        if not self._blocks or self._total_size <= 0:
            painter.setPen(QPen(text_secondary))
            font = QFont("Inter", 11)
            font.setItalic(True)
            painter.setFont(font)
            painter.drawText(
                0, 0, w, h,
                Qt.AlignmentFlag.AlignCenter,
                "No memory blocks configured."
            )
            painter.end()
            return

        pad_x = 20
        bar_y = 20
        bar_h = 56
        bar_w = w - (2 * pad_x)
        scale = bar_w / float(self._total_size)

        # Draw each block
        font_block = QFont("Inter", 9)
        font_block.setBold(True)
        font_sub = QFont("Inter", 8)
        font_addr = QFont("Inter", 8)

        # Track address boundary ticks
        address_ticks = set()

        for idx, block in enumerate(self._blocks):
            bx = pad_x + int(block.start_address * scale)
            # Ensure last block reaches exact right border
            if idx == len(self._blocks) - 1:
                bw = (pad_x + bar_w) - bx
            else:
                bw = max(6, int(block.size * scale))

            address_ticks.add((block.start_address, bx))
            address_ticks.add((block.end_address, bx + bw))

            is_selected = block.is_allocated and (block.allocation_id == self._selected_id)

            if block.is_allocated:
                # Color based on allocation ID or index
                alloc_key = block.allocation_id or str(idx)
                color_idx = abs(hash(alloc_key)) % len(self.PALETTE)
                base_color = QColor(self.PALETTE[color_idx])

                if is_selected:
                    fill_color = base_color
                    border_pen = QPen(QColor("#FFFFFF" if is_dark else "#0F172A"), 2)
                else:
                    fill_color = base_color
                    border_pen = QPen(QColor(base_color.darker(120) if is_dark else base_color.lighter(110)), 1)

                painter.setPen(border_pen)
                painter.setBrush(QBrush(fill_color))
                painter.drawRoundedRect(bx, bar_y, bw, bar_h, 4, 4)

                # Inner text
                painter.setPen(QPen(QColor("#FFFFFF")))
                if bw >= 50:
                    painter.setFont(font_block)
                    display_name = block.name or block.allocation_id or f"Alloc {idx}"
                    painter.drawText(bx + 4, bar_y + 4, bw - 8, 20, Qt.AlignmentFlag.AlignCenter, display_name)
                    painter.setFont(font_sub)
                    painter.drawText(bx + 4, bar_y + 26, bw - 8, 16, Qt.AlignmentFlag.AlignCenter, f"{block.size} u")
                elif bw >= 24:
                    painter.setFont(font_block)
                    painter.drawText(bx + 2, bar_y + 16, bw - 4, 20, Qt.AlignmentFlag.AlignCenter, str(block.allocation_id or ""))
            else:
                # Free block
                free_bg = QColor("#334155" if is_dark else "#F1F5F9")
                free_border = QColor("#475569" if is_dark else "#CBD5E1")
                painter.setPen(QPen(free_border, 1, Qt.PenStyle.DashLine if hasattr(Qt, "PenStyle") else Qt.DashLine if hasattr(Qt, "DashLine") else 1))
                painter.setBrush(QBrush(free_bg))
                painter.drawRoundedRect(bx, bar_y, bw, bar_h, 4, 4)

                # Free text
                painter.setPen(QPen(text_secondary))
                if bw >= 50:
                    painter.setFont(font_block)
                    painter.drawText(bx + 4, bar_y + 4, bw - 8, 20, Qt.AlignmentFlag.AlignCenter, "FREE")
                    painter.setFont(font_sub)
                    painter.drawText(bx + 4, bar_y + 26, bw - 8, 16, Qt.AlignmentFlag.AlignCenter, f"{block.size} u")
                elif bw >= 28:
                    painter.setFont(font_sub)
                    painter.drawText(bx + 2, bar_y + 16, bw - 4, 20, Qt.AlignmentFlag.AlignCenter, f"{block.size}")

        # Draw Address Ruler Ticks below the memory bar
        painter.setFont(font_addr)
        painter.setPen(QPen(text_secondary))

        sorted_ticks = sorted(list(address_ticks), key=lambda t: t[0])
        last_x_drawn = -100

        for addr, tick_x in sorted_ticks:
            # Prevent overlapping address labels
            if tick_x - last_x_drawn < 32 and addr != sorted_ticks[-1][0]:
                continue
            last_x_drawn = tick_x

            # Small tick line
            painter.drawLine(tick_x, bar_y + bar_h, tick_x, bar_y + bar_h + 4)
            # Label
            painter.drawText(
                tick_x - 24, bar_y + bar_h + 6, 48, 16,
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                str(addr)
            )

        painter.end()
