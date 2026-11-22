"""DiskTrajectoryWidget — visualizes disk head seek trajectory in PRIME OS."""

from typing import List, Optional
from core.disk.models import DiskResult, MovementType
from ui.qt_compat import (
    QWidget, QPainter, QColor, QPen, QBrush, QFont, Qt, QSizePolicy, PYSIDE_AVAILABLE
)


class DiskTrajectoryWidget(QWidget):
    """Custom 2D canvas plotting disk cylinder trajectory over time/steps."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._result: Optional[DiskResult] = None
        self._current_step_limit: Optional[int] = None  # For step-by-step playback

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

        # Canvas background
        painter.fillRect(0, 0, w, h, QColor("#FFFFFF"))

        if not self._result or not self._result.full_path:
            # Draw placeholder message
            painter.setPen(QColor("#94A3B8"))
            font = QFont("sans-serif", 12)
            painter.setFont(font)
            painter.drawText(0, 0, w, h, Qt.AlignmentFlag.AlignCenter, "No disk simulation data to display.")
            painter.end()
            return

        res = self._result
        min_cyl = res.config.min_cylinder
        max_cyl = res.config.max_cylinder
        cyl_range = max(1, max_cyl - min_cyl)

        # Margins
        pad_left = 60
        pad_right = 40
        pad_top = 40
        pad_bottom = 40

        plot_w = w - pad_left - pad_right
        plot_h = h - pad_top - pad_bottom

        # Path points: step index -> cylinder
        full_pts = res.full_path
        total_steps = len(full_pts) - 1

        # Visible steps based on step limit
        visible_count = len(full_pts)
        if self._current_step_limit is not None:
            visible_count = min(len(full_pts), self._current_step_limit + 1)

        # Coordinate transformation
        def get_xy(step_i: int, cyl: int) -> tuple[float, float]:
            if total_steps > 0:
                x = pad_left + (step_i / total_steps) * plot_w
            else:
                x = pad_left + plot_w / 2
            # Cylinder on vertical axis: min_cyl at top, max_cyl at bottom (standard disk diagram)
            y = pad_top + ((cyl - min_cyl) / cyl_range) * plot_h
            return x, y

        # Draw Grid & Cylinder Reference Lines
        pen_grid = QPen(QColor("#E2E8F0"), 1)
        pen_grid.setStyle(Qt.PenStyle.DashLine if hasattr(Qt, "PenStyle") else 2)
        painter.setPen(pen_grid)

        # Y-axis reference lines (5 intervals)
        intervals = [
            min_cyl,
            int(min_cyl + 0.25 * cyl_range),
            int(min_cyl + 0.50 * cyl_range),
            int(min_cyl + 0.75 * cyl_range),
            max_cyl
        ]
        label_font = QFont("sans-serif", 9)
        painter.setFont(label_font)

        for c_val in intervals:
            _, y = get_xy(0, c_val)
            painter.setPen(QPen(QColor("#F1F5F9"), 1))
            painter.drawLine(pad_left, int(y), w - pad_right, int(y))
            # Label
            painter.setPen(QColor("#64748B"))
            painter.drawText(10, int(y + 4), f"{c_val:>4}")

        # Draw X-axis step ticks
        for s_i in range(total_steps + 1):
            x, _ = get_xy(s_i, min_cyl)
            painter.setPen(QPen(QColor("#E2E8F0"), 1))
            painter.drawLine(int(x), pad_top, int(x), h - pad_bottom)
            # Step label at bottom
            painter.setPen(QColor("#94A3B8"))
            step_lbl = f"S{s_i}" if s_i > 0 else "Init"
            painter.drawText(int(x - 14), h - pad_bottom + 18, step_lbl)

        # Draw Trajectory Segments
        for s in range(visible_count - 1):
            from_cyl = full_pts[s]
            to_cyl = full_pts[s + 1]
            x1, y1 = get_xy(s, from_cyl)
            x2, y2 = get_xy(s + 1, to_cyl)

            # Determine movement type from movements list
            mov_type = MovementType.SERVICE
            if s < len(res.movements):
                mov_type = res.movements[s].movement_type

            # Color and pen based on movement type
            if mov_type == MovementType.WRAPAROUND:
                pen_line = QPen(QColor("#EF4444"), 2)  # Crimson for wrap jumps
                pen_line.setStyle(Qt.PenStyle.DotLine if hasattr(Qt, "PenStyle") else 3)
            elif mov_type == MovementType.BOUNDARY:
                pen_line = QPen(QColor("#F59E0B"), 2)  # Amber for boundary sweep
                pen_line.setStyle(Qt.PenStyle.DashLine if hasattr(Qt, "PenStyle") else 2)
            else:
                pen_line = QPen(QColor("#4F46E5"), 2)  # Indigo for normal service

            painter.setPen(pen_line)
            painter.drawLine(int(x1), int(y1), int(x2), int(y2))

        # Draw Nodes / Markers
        for s in range(visible_count):
            cyl = full_pts[s]
            x, y = get_xy(s, cyl)

            if s == 0:
                # Initial head: Emerald circle
                painter.setPen(QPen(QColor("#059669"), 2))
                painter.setBrush(QBrush(QColor("#10B981")))
                painter.drawEllipse(int(x - 6), int(y - 6), 12, 12)
                # Value label
                painter.setPen(QColor("#065F46"))
                font_bold = QFont("sans-serif", 9, QFont.Weight.Bold if hasattr(QFont, "Weight") else 75)
                painter.setFont(font_bold)
                painter.drawText(int(x + 8), int(y - 6), f"{cyl}")
            else:
                mov = res.movements[s - 1] if s - 1 < len(res.movements) else None
                if mov and mov.movement_type == MovementType.WRAPAROUND:
                    # Red wrap target
                    painter.setPen(QPen(QColor("#991B1B"), 2))
                    painter.setBrush(QBrush(QColor("#F87171")))
                    painter.drawRect(int(x - 5), int(y - 5), 10, 10)
                elif mov and mov.movement_type == MovementType.BOUNDARY:
                    # Amber diamond
                    painter.setPen(QPen(QColor("#B45309"), 2))
                    painter.setBrush(QBrush(QColor("#FBBF24")))
                    painter.drawRect(int(x - 4), int(y - 4), 8, 8)
                else:
                    # Indigo service circle
                    painter.setPen(QPen(QColor("#3730A3"), 2))
                    painter.setBrush(QBrush(QColor("#6366F1")))
                    painter.drawEllipse(int(x - 5), int(y - 5), 10, 10)

                # Cylinder value label
                painter.setPen(QColor("#1E293B"))
                font_node = QFont("sans-serif", 8)
                painter.setFont(font_node)
                painter.drawText(int(x + 7), int(y + 4), f"{cyl}")

        # Legend in top-right
        leg_x = w - pad_right - 260
        leg_y = 10
        painter.setFont(QFont("sans-serif", 8))

        # Service legend
        painter.setPen(QPen(QColor("#4F46E5"), 2))
        painter.drawLine(leg_x, leg_y + 6, leg_x + 16, leg_y + 6)
        painter.setPen(QColor("#334155"))
        painter.drawText(leg_x + 20, leg_y + 10, "Service")

        # Boundary legend
        painter.setPen(QPen(QColor("#F59E0B"), 2))
        painter.drawLine(leg_x + 80, leg_y + 6, leg_x + 96, leg_y + 6)
        painter.setPen(QColor("#334155"))
        painter.drawText(leg_x + 100, leg_y + 10, "Boundary")

        # Wrap jump legend
        painter.setPen(QPen(QColor("#EF4444"), 2))
        painter.drawLine(leg_x + 165, leg_y + 6, leg_x + 181, leg_y + 6)
        painter.setPen(QColor("#334155"))
        painter.drawText(leg_x + 185, leg_y + 10, "Wraparound")

        painter.end()
