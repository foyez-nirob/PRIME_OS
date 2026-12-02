"""Interactive Gantt Chart visualization component for CPU Scheduling in PRIME OS."""

from typing import List, Optional
from core.scheduling.models import GanttBlock
from ui.qt_compat import (
    QWidget, Qt, QPainter, QColor, QPen, QBrush, QSizePolicy
)
from ui.themes.theme_manager import (
    ThemeManager, CHART_PALETTE, get_ui_font, get_mono_font
)


def _contrast_text_color(bg: QColor) -> QColor:
    """Return high-contrast ink color against a painted bar fill."""
    luma = 0.299 * bg.red() + 0.587 * bg.green() + 0.114 * bg.blue()
    return QColor("#181A1B") if luma > 160 else QColor("#FCFCFA")


class GanttChartWidget(QWidget):
    """Vector-rendered interactive Gantt Chart displaying CPU timeline intervals."""

    PALETTE = CHART_PALETTE

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(112)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._gantt_blocks: List[GanttBlock] = []
        self._total_time: int = 0
        self._current_tick: Optional[int] = None
        self._theme_mgr = ThemeManager.get_instance()
        self._theme_mgr.theme_changed.connect(lambda _mode: self.update())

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
        if hasattr(QPainter, "RenderHint"):
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        t = self._theme_mgr.tokens

        bg_color = QColor(t["surface_elevated"])
        border_color = QColor(t["border"])
        subtext_color = QColor(t["text_secondary"])

        painter.setPen(QPen(border_color, 1))
        painter.setBrush(QBrush(bg_color))
        painter.drawRoundedRect(1, 1, w - 2, h - 2, 6, 6)

        if not self._gantt_blocks or self._total_time <= 0:
            painter.setPen(QPen(subtext_color))
            painter.setFont(get_ui_font(11))
            painter.drawText(
                0, 0, w, h,
                Qt.AlignmentFlag.AlignCenter,
                "Execute scheduling simulation to render the CPU Gantt Chart."
            )
            painter.end()
            return

        pad_x = 22
        block_y = 18
        block_h = 44
        chart_width = max(1, w - (2 * pad_x))
        scale = chart_width / float(self._total_time)

        time_points = set()

        for block in self._gantt_blocks:
            bx = pad_x + int(block.start_time * scale)
            bw = max(4, int(block.duration * scale))

            time_points.add((block.start_time, pad_x + int(block.start_time * scale)))
            time_points.add((block.end_time, pad_x + int(block.end_time * scale)))

            if block.is_idle:
                fill_color = QColor(t["surface_subtle"])
                block_pen = QPen(QColor(t["border_strong"]), 1)
                label_color = QColor(t["text_secondary"])
            else:
                idx = (block.pid - 1) % len(self.PALETTE) if block.pid else 0
                fill_color = QColor(self.PALETTE[idx])
                block_pen = QPen(fill_color.darker(115), 1)
                label_color = _contrast_text_color(fill_color)

            painter.setPen(block_pen)
            painter.setBrush(QBrush(fill_color))
            painter.drawRoundedRect(bx, block_y, bw, block_h, 3, 3)

            if bw >= 24:
                painter.setPen(QPen(label_color))
                painter.setFont(get_mono_font(10 if bw >= 44 else 9, bold=True))

                label = "IDLE" if block.is_idle else f"P{block.pid}"
                if bw >= 86 and not block.is_idle:
                    label = f"{block.process_name} (P{block.pid})"

                painter.drawText(
                    bx + 2, block_y, bw - 4, block_h,
                    Qt.AlignmentFlag.AlignCenter,
                    label
                )

        # Draw Time Tick Marks and Labels below chart
        painter.setPen(QPen(subtext_color))
        painter.setFont(get_mono_font(9))

        sorted_points = sorted(list(time_points), key=lambda x: x[0])
        last_drawn_x = -100

        for t_val, px in sorted_points:
            if px - last_drawn_x >= 22:
                painter.drawLine(px, block_y + block_h, px, block_y + block_h + 4)
                painter.drawText(
                    px - 16, block_y + block_h + 6, 32, 16,
                    Qt.AlignmentFlag.AlignCenter,
                    str(t_val)
                )
                last_drawn_x = px

        # Draw Current Playhead Indicator if active
        if self._current_tick is not None:
            playhead_color = QColor(t["error"])
            playhead_x = pad_x + int(min(self._current_tick, self._total_time) * scale)
            painter.setPen(QPen(playhead_color, 2))
            painter.drawLine(playhead_x, block_y - 4, playhead_x, block_y + block_h + 6)

            painter.setBrush(QBrush(playhead_color))
            painter.drawEllipse(playhead_x - 3, block_y - 7, 6, 6)

        painter.end()
