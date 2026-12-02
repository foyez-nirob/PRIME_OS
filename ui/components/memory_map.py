"""Linear Contiguous Memory Map visualization widget for PRIME OS."""

from typing import List, Optional
from core.memory.memory_block import MemoryBlock
from ui.qt_compat import (
    QWidget, Qt, QPainter, QColor, QPen, QBrush, QSizePolicy, Signal
)
from ui.themes.theme_manager import (
    ThemeManager, CHART_PALETTE, get_ui_font, get_mono_font
)


def _contrast_text_color(bg: QColor) -> QColor:
    """Return high-contrast ink color against a painted partition fill."""
    luma = 0.299 * bg.red() + 0.587 * bg.green() + 0.114 * bg.blue()
    return QColor("#181A1B") if luma > 160 else QColor("#FCFCFA")


class MemoryMapWidget(QWidget):
    """Vector-rendered interactive contiguous memory partition map."""

    block_selected = Signal(str)  # Emits allocation_id on click

    PALETTE = CHART_PALETTE

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(118)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._blocks: List[MemoryBlock] = []
        self._total_size: int = 1000
        self._selected_id: Optional[str] = None
        self._theme_mgr = ThemeManager.get_instance()
        self._theme_mgr.theme_changed.connect(lambda _mode: self.update())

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
        bar_y = 20
        bar_h = 56
        bar_w = w - (2 * pad_x)

        if bar_w <= 0 or self._total_size <= 0:
            return

        if not (bar_y <= click_y <= bar_y + bar_h):
            return

        scale = bar_w / float(self._total_size)
        for idx, block in enumerate(self._blocks):
            bx = pad_x + int(block.start_address * scale)
            if idx == len(self._blocks) - 1:
                bw = (pad_x + bar_w) - bx
            else:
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
        if hasattr(QPainter, "RenderHint"):
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        t = self._theme_mgr.tokens
        is_dark = self._theme_mgr.is_dark

        bg_card = QColor(t["surface_elevated"])
        border_card = QColor(t["border"])
        text_primary = QColor(t["text_primary"])
        text_secondary = QColor(t["text_secondary"])

        painter.setPen(QPen(border_card, 1))
        painter.setBrush(QBrush(bg_card))
        painter.drawRoundedRect(1, 1, w - 2, h - 2, 6, 6)

        if not self._blocks or self._total_size <= 0:
            painter.setPen(QPen(text_secondary))
            painter.setFont(get_ui_font(11))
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
        bar_w = max(1, w - (2 * pad_x))
        scale = bar_w / float(self._total_size)

        font_block = get_ui_font(10, semibold=True)
        font_sub = get_mono_font(9)
        font_addr = get_mono_font(9)

        address_ticks = set()

        for idx, block in enumerate(self._blocks):
            bx = pad_x + int(block.start_address * scale)
            if idx == len(self._blocks) - 1:
                bw = (pad_x + bar_w) - bx
            else:
                bw = max(6, int(block.size * scale))

            address_ticks.add((block.start_address, bx))
            address_ticks.add((block.end_address, bx + bw))

            is_selected = block.is_allocated and (block.allocation_id == self._selected_id)

            if block.is_allocated:
                alloc_key = block.allocation_id or str(idx)
                color_idx = abs(hash(alloc_key)) % len(self.PALETTE)
                base_color = QColor(self.PALETTE[color_idx])

                if is_selected:
                    border_pen = QPen(text_primary, 2)
                else:
                    border_pen = QPen(
                        base_color.darker(125) if is_dark else base_color.darker(110),
                        1,
                    )

                painter.setPen(border_pen)
                painter.setBrush(QBrush(base_color))
                painter.drawRoundedRect(bx, bar_y, bw, bar_h, 3, 3)

                painter.setPen(QPen(_contrast_text_color(base_color)))
                if bw >= 56:
                    painter.setFont(font_block)
                    display_name = block.name or block.allocation_id or f"Alloc {idx}"
                    painter.drawText(
                        bx + 4, bar_y + 6, bw - 8, 20,
                        Qt.AlignmentFlag.AlignCenter, display_name
                    )
                    painter.setFont(font_sub)
                    painter.drawText(
                        bx + 4, bar_y + 28, bw - 8, 18,
                        Qt.AlignmentFlag.AlignCenter, f"{block.size} u"
                    )
                elif bw >= 24:
                    painter.setFont(get_mono_font(9, bold=True))
                    painter.drawText(
                        bx + 2, bar_y + 18, bw - 4, 20,
                        Qt.AlignmentFlag.AlignCenter, str(block.allocation_id or "")
                    )
            else:
                free_bg = QColor(t["surface_subtle"])
                free_border = QColor(t["border_strong"])
                pen_style = Qt.PenStyle.DashLine if hasattr(Qt, "PenStyle") else 2
                painter.setPen(QPen(free_border, 1, pen_style))
                painter.setBrush(QBrush(free_bg))
                painter.drawRoundedRect(bx, bar_y, bw, bar_h, 3, 3)

                painter.setPen(QPen(text_secondary))
                if bw >= 54:
                    painter.setFont(font_block)
                    painter.drawText(
                        bx + 4, bar_y + 6, bw - 8, 20,
                        Qt.AlignmentFlag.AlignCenter, "FREE"
                    )
                    painter.setFont(font_sub)
                    painter.drawText(
                        bx + 4, bar_y + 28, bw - 8, 18,
                        Qt.AlignmentFlag.AlignCenter, f"{block.size} u"
                    )
                elif bw >= 28:
                    painter.setFont(font_sub)
                    painter.drawText(
                        bx + 2, bar_y + 18, bw - 4, 20,
                        Qt.AlignmentFlag.AlignCenter, f"{block.size}"
                    )

        # Draw Address Ruler Ticks below the memory bar
        painter.setFont(font_addr)
        painter.setPen(QPen(text_secondary))

        sorted_ticks = sorted(list(address_ticks), key=lambda item: item[0])
        last_x_drawn = -100

        for addr, tick_x in sorted_ticks:
            if tick_x - last_x_drawn < 34 and addr != sorted_ticks[-1][0]:
                continue
            last_x_drawn = tick_x

            painter.drawLine(tick_x, bar_y + bar_h, tick_x, bar_y + bar_h + 4)
            painter.drawText(
                tick_x - 24, bar_y + bar_h + 6, 48, 16,
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                str(addr)
            )

        painter.end()
