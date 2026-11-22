"""Interactive Gantt Chart visualization component for CPU Scheduling in PRIME OS."""

from typing import List, Optional
from core.scheduling.models import GanttBlock
from ui.qt_compat import (
    QWidget, Qt, QPainter, QColor, QPen, QBrush, QFont, QSizePolicy
)
from ui.themes.theme_manager import ThemeManager


class GanttChartWidget(QWidget):
    """Vector-rendered interactive Gantt Chart displaying CPU timeline intervals."""

    PALETTE = [
        "#4F46E5",  # Indigo
        "#0EA5E9",  # Sky
        "#10B981",  # Emerald
        "#F59E0B",  # Amber
        "#8B5CF6",  # Violet
        "#EC4899",  # Pink
        "#F43F5E",  # Rose
        "#14B8A6",  # Teal
        "#6366F1",  # Accent
        "#3B82F6",  # Blue
    ]

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(110)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._gantt_blocks: List[GanttBlock] = []
        self._total_time: int = 0
        self._current_tick: Optional[int] = None
        self._theme_mgr = ThemeManager.get_instance()

    def set_data(
        self,
        gantt_blocks: List[GanttBlock],
        total_time: int,
        current_tick: Optional[int] = None
    ) -> None:
        """Update Gantt blocks and trigger redraw."""
        self._gantt_blocks = gantt_blocks
        self._total_time = total_time
        self._current_tick = current_tick
        self.update()

    def set_playhead(self, current_tick: Optional[int]) -> None:
        """Update current playback tick position without re-parsing blocks."""
        self._current_tick = current_tick
        self.update()

    def paintEvent(self, event: object) -> None:
        """Render the timeline, process intervals, boundary ticks, and playhead."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        is_dark = self._theme_mgr.is_dark

        # Background card fill
        bg_color = QColor("#1E293B" if is_dark else "#FFFFFF")
        border_color = QColor("#334155" if is_dark else "#E2E8F0")
        text_color = QColor("#F8FAFC" if is_dark else "#0F172A")
        subtext_color = QColor("#94A3B8" if is_dark else "#64748B")

        painter.setPen(QPen(border_color, 1))
        painter.setBrush(QBrush(bg_color))
        painter.drawRoundedRect(1, 1, w - 2, h - 2, 8, 8)

        if not self._gantt_blocks or self._total_time <= 0:
            painter.setPen(QPen(subtext_color))
            font = QFont("Inter", 11)
            font.setItalic(True)
            painter.setFont(font)
            painter.drawText(
                0, 0, w, h,
                Qt.AlignmentFlag.AlignCenter,
                "Execute scheduling simulation to render the CPU Gantt Chart."
            )
            painter.end()
            return

        pad_x = 24
        block_y = 16
        block_h = 44
        chart_width = w - (2 * pad_x)
        scale = chart_width / float(self._total_time)

        # Draw Gantt Interval Blocks
        time_points = set()

        for block in self._gantt_blocks:
            bx = pad_x + int(block.start_time * scale)
            bw = max(4, int(block.duration * scale))

            time_points.add((block.start_time, pad_x + int(block.start_time * scale)))
            time_points.add((block.end_time, pad_x + int(block.end_time * scale)))

            if block.is_idle:
                fill_color = QColor("#334155" if is_dark else "#E2E8F0")
                block_pen = QPen(QColor("#475569" if is_dark else "#CBD5E1"), 1)
                label_color = QColor("#94A3B8" if is_dark else "#64748B")
            else:
                idx = (block.pid - 1) % len(self.PALETTE) if block.pid else 0
                fill_color = QColor(self.PALETTE[idx])
                block_pen = QPen(fill_color.darker(110), 1)
                label_color = QColor("#FFFFFF")

            painter.setPen(block_pen)
            painter.setBrush(QBrush(fill_color))
            painter.drawRoundedRect(bx, block_y, bw, block_h, 4, 4)

            # Block Text
            if bw >= 24:
                painter.setPen(QPen(label_color))
                font = QFont("Inter", 10 if bw >= 40 else 9)
                font.setBold(True)
                painter.setFont(font)

                label = "IDLE" if block.is_idle else f"P{block.pid}"
                if bw >= 70 and not block.is_idle:
                    label = f"{block.process_name} (P{block.pid})"

                painter.drawText(
                    bx, block_y, bw, block_h,
                    Qt.AlignmentFlag.AlignCenter,
                    label
                )

        # Draw Time Tick Marks and Labels below chart
        painter.setPen(QPen(subtext_color))
        tick_font = QFont("Inter", 9)
        painter.setFont(tick_font)

        sorted_points = sorted(list(time_points), key=lambda x: x[0])
        last_drawn_x = -100

        for t_val, px in sorted_points:
            # Prevent overlapping time labels
            if px - last_drawn_x >= 20:
                painter.drawLine(px, block_y + block_h, px, block_y + block_h + 4)
                painter.drawText(
                    px - 15, block_y + block_h + 6, 30, 16,
                    Qt.AlignmentFlag.AlignCenter,
                    str(t_val)
                )
                last_drawn_x = px

        # Draw Current Playhead Indicator if active
        if self._current_tick is not None:
            playhead_x = pad_x + int(min(self._current_tick, self._total_time) * scale)
            playhead_pen = QPen(QColor("#EF4444"), 2)
            painter.setPen(playhead_pen)
            painter.drawLine(playhead_x, block_y - 4, playhead_x, block_y + block_h + 6)

            # Small marker triangle/circle at top
            painter.setBrush(QBrush(QColor("#EF4444")))
            painter.drawEllipse(playhead_x - 3, block_y - 7, 6, 6)

        painter.end()
