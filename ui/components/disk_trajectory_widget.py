"""DiskTrajectoryWidget — visualizes disk head seek trajectory in PRIME OS."""

from typing import Optional
from core.disk.models import DiskResult, MovementType
from ui.qt_compat import (
    QWidget, QPainter, QColor, QPen, QBrush, Qt, QSizePolicy
)
from ui.themes.theme_manager import (
    ThemeManager, get_ui_font, get_mono_font
)


class DiskTrajectoryWidget(QWidget):
    """Custom 2D canvas plotting disk cylinder trajectory over time/steps."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._result: Optional[DiskResult] = None
        self._current_step_limit: Optional[int] = None
        self._theme_mgr = ThemeManager.get_instance()
        self._theme_mgr.theme_changed.connect(lambda _mode: self.update())

    def set_result(self, result: Optional[DiskResult], step_limit: Optional[int] = None) -> None:
        """Update active result and trigger repaint."""
        self._result = result
        self._current_step_limit = step_limit
        self.update()

    def set_step_limit(self, step_limit: Optional[int]) -> None:
        """Update step limit for step-by-step visualization."""
        self._current_step_limit = step_limit
        self.update()

    def paintEvent(self, event: object) -> None:
        """Render the 2D cylinder seek graph."""
        painter = QPainter(self)
        if hasattr(QPainter, "RenderHint"):
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        w = self.width()
        h = self.height()
        t = self._theme_mgr.tokens

        bg_card = QColor(t["surface_elevated"])
        border_card = QColor(t["border"])
        text_primary = QColor(t["text_primary"])
        text_secondary = QColor(t["text_secondary"])
        text_muted = QColor(t["text_muted"])
        grid_color = QColor(t["border"])

        c_service = QColor(t["accent"])
        c_boundary = QColor(t["warning"])
        c_wrap = QColor(t["error"])
        c_init = QColor(t["success"])

        painter.setPen(QPen(border_card, 1))
        painter.setBrush(QBrush(bg_card))
        painter.drawRoundedRect(1, 1, w - 2, h - 2, 6, 6)

        if not self._result or not self._result.full_path:
            painter.setPen(text_secondary)
            painter.setFont(get_ui_font(11))
            painter.drawText(
                0, 0, w, h,
                Qt.AlignmentFlag.AlignCenter,
                "No disk simulation data to display."
            )
            painter.end()
            return

        res = self._result
        min_cyl = res.config.min_cylinder
        max_cyl = res.config.max_cylinder
        cyl_range = max(1, max_cyl - min_cyl)

        pad_left = 58
        pad_right = 32
        pad_top = 38
        pad_bottom = 36

        plot_w = max(1, w - pad_left - pad_right)
        plot_h = max(1, h - pad_top - pad_bottom)

        full_pts = res.full_path
        total_steps = len(full_pts) - 1

        visible_count = len(full_pts)
        if self._current_step_limit is not None:
            visible_count = min(len(full_pts), self._current_step_limit + 1)

        def get_xy(step_i: int, cyl: int) -> tuple[float, float]:
            if total_steps > 0:
                x = pad_left + (step_i / total_steps) * plot_w
            else:
                x = pad_left + plot_w / 2
            y = pad_top + ((cyl - min_cyl) / cyl_range) * plot_h
            return x, y

        # Y-axis cylinder reference lines (5 intervals)
        intervals = [
            min_cyl,
            int(min_cyl + 0.25 * cyl_range),
            int(min_cyl + 0.50 * cyl_range),
            int(min_cyl + 0.75 * cyl_range),
            max_cyl,
        ]
        painter.setFont(get_mono_font(9))
        dash_style = Qt.PenStyle.DashLine if hasattr(Qt, "PenStyle") else 2
        dot_style = Qt.PenStyle.DotLine if hasattr(Qt, "PenStyle") else 3

        for c_val in intervals:
            _, y = get_xy(0, c_val)
            painter.setPen(QPen(grid_color, 1, dash_style))
            painter.drawLine(pad_left, int(y), w - pad_right, int(y))

            painter.setPen(text_secondary)
            painter.drawText(
                8, int(y - 7), 44, 14,
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                str(c_val),
            )

        # X-axis step vertical guides with overlap guard
        last_step_x = -100
        for s_i in range(total_steps + 1):
            x, _ = get_xy(s_i, min_cyl)
            painter.setPen(QPen(grid_color, 1))
            painter.drawLine(int(x), pad_top, int(x), h - pad_bottom)
            if x - last_step_x >= 32 or s_i == total_steps:
                painter.setPen(text_muted)
                step_lbl = f"S{s_i}" if s_i > 0 else "Init"
                painter.drawText(
                    int(x - 16), h - pad_bottom + 6, 32, 16,
                    Qt.AlignmentFlag.AlignCenter, step_lbl
                )
                last_step_x = x

        # Draw Trajectory Segments
        for s in range(visible_count - 1):
            from_cyl = full_pts[s]
            to_cyl = full_pts[s + 1]
            x1, y1 = get_xy(s, from_cyl)
            x2, y2 = get_xy(s + 1, to_cyl)

            mov_type = MovementType.SERVICE
            if s < len(res.movements):
                mov_type = res.movements[s].movement_type

            if mov_type == MovementType.WRAPAROUND:
                pen_line = QPen(c_wrap, 2, dot_style)
            elif mov_type == MovementType.BOUNDARY:
                pen_line = QPen(c_boundary, 2, dash_style)
            else:
                pen_line = QPen(c_service, 2)

            painter.setPen(pen_line)
            painter.drawLine(int(x1), int(y1), int(x2), int(y2))

        # Draw Nodes / Markers
        for s in range(visible_count):
            cyl = full_pts[s]
            x, y = get_xy(s, cyl)

            if s == 0:
                painter.setPen(QPen(c_init.darker(125), 2))
                painter.setBrush(QBrush(c_init))
                painter.drawEllipse(int(x - 5), int(y - 5), 10, 10)
                painter.setPen(c_init)
                painter.setFont(get_mono_font(9, bold=True))
                painter.drawText(int(x + 8), int(y + 4), f"{cyl}")
            else:
                mov = res.movements[s - 1] if s - 1 < len(res.movements) else None
                if mov and mov.movement_type == MovementType.WRAPAROUND:
                    painter.setPen(QPen(c_wrap.darker(125), 2))
                    painter.setBrush(QBrush(c_wrap))
                    painter.drawRect(int(x - 4), int(y - 4), 8, 8)
                elif mov and mov.movement_type == MovementType.BOUNDARY:
                    painter.setPen(QPen(c_boundary.darker(125), 2))
                    painter.setBrush(QBrush(c_boundary))
                    painter.drawRect(int(x - 4), int(y - 4), 8, 8)
                else:
                    painter.setPen(QPen(c_service.darker(125), 2))
                    painter.setBrush(QBrush(c_service))
                    painter.drawEllipse(int(x - 4), int(y - 4), 8, 8)

                painter.setPen(text_primary)
                painter.setFont(get_mono_font(9))
                painter.drawText(int(x + 7), int(y + 4), f"{cyl}")

        # Legend in top-right (clamped cleanly within plot bounds)
        leg_x = max(pad_left, w - pad_right - 252)
        leg_y = 12
        painter.setFont(get_ui_font(9))

        painter.setPen(QPen(c_service, 2))
        painter.drawLine(leg_x, leg_y + 6, leg_x + 14, leg_y + 6)
        painter.setPen(text_secondary)
        painter.drawText(leg_x + 18, leg_y + 10, "Service")

        painter.setPen(QPen(c_boundary, 2, dash_style))
        painter.drawLine(leg_x + 74, leg_y + 6, leg_x + 88, leg_y + 6)
        painter.setPen(text_secondary)
        painter.drawText(leg_x + 92, leg_y + 10, "Boundary")

        painter.setPen(QPen(c_wrap, 2, dot_style))
        painter.drawLine(leg_x + 156, leg_y + 6, leg_x + 170, leg_y + 6)
        painter.setPen(text_secondary)
        painter.drawText(leg_x + 174, leg_y + 10, "Wraparound")

        painter.end()
