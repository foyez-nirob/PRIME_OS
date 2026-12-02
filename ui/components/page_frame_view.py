"""Physical Page Frame visualization widget for Virtual Memory in PRIME OS."""

from typing import List, Optional
from ui.qt_compat import (
    QWidget, Qt, QPainter, QColor, QPen, QBrush, QSizePolicy
)
from ui.themes.theme_manager import (
    ThemeManager, get_ui_font, get_mono_font
)


def _soft_tint(color_hex: str, is_dark: bool) -> QColor:
    """Create a subtle semi-transparent fill matching light/dark contrast."""
    base = QColor(color_hex)
    return QColor(base.red(), base.green(), base.blue(), 36 if is_dark else 24)


class PageFrameWidget(QWidget):
    """Vector-rendered interactive visualizer for physical memory page frame slots."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(134)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._frame_count: int = 3
        self._frames: List[Optional[int]] = [None] * 3
        self._highlighted_frame: Optional[int] = None
        self._is_hit: bool = False
        self._victim_page: Optional[int] = None
        self._status_summary: str = "Ready. Configure sequence and run simulation."
        self._theme_mgr = ThemeManager.get_instance()
        self._theme_mgr.theme_changed.connect(lambda _mode: self.update())

    def set_data(
        self,
        frames: List[Optional[int]],
        frame_count: int,
        highlighted_frame: Optional[int] = None,
        is_hit: bool = False,
        victim_page: Optional[int] = None,
        status_summary: str = ""
    ) -> None:
        """Update frame slot data and trigger redraw."""
        self._frame_count = max(1, frame_count)
        self._frames = list(frames)
        while len(self._frames) < self._frame_count:
            self._frames.append(None)
        self._highlighted_frame = highlighted_frame
        self._is_hit = is_hit
        self._victim_page = victim_page
        self._status_summary = status_summary
        self.update()

    def paintEvent(self, event: object) -> None:
        """Render physical frame slots with active/hit/fault highlights."""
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

        # Header summary text
        painter.setFont(get_ui_font(11, semibold=True))
        painter.setPen(QPen(text_primary))
        painter.drawText(
            20, 12, max(40, w - 40), 20,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            self._status_summary,
        )

        # Frame slots row
        slot_y = 40
        slot_h = 78
        pad_x = 20
        total_slots = max(1, self._frame_count)
        spacing = 12

        available_w = w - (2 * pad_x) - ((total_slots - 1) * spacing)
        slot_w = min(116, max(54, available_w // total_slots))
        start_x = pad_x

        font_header = get_ui_font(9, semibold=True)
        font_page = get_mono_font(18, bold=True)
        font_sub = get_mono_font(9)

        for i in range(total_slots):
            sx = start_x + (i * (slot_w + spacing))
            page_val = self._frames[i] if i < len(self._frames) else None
            is_active_target = (i == self._highlighted_frame)

            if is_active_target:
                if self._is_hit:
                    border_color = QColor(t["success"])
                    slot_bg = _soft_tint(t["success"], is_dark)
                    badge_color = QColor(t["success"])
                elif self._victim_page is not None:
                    border_color = QColor(t["warning"])
                    slot_bg = _soft_tint(t["warning"], is_dark)
                    badge_color = QColor(t["warning"])
                else:
                    border_color = QColor(t["accent"])
                    slot_bg = QColor(t["accent_subtle"])
                    badge_color = QColor(t["accent"])
                pen = QPen(border_color, 2)
            else:
                border_color = QColor(t["border_strong"])
                slot_bg = QColor(t["surface_subtle"])
                pen = QPen(border_color, 1)
                badge_color = QColor(t["accent"])

            painter.setPen(pen)
            painter.setBrush(QBrush(slot_bg))
            painter.drawRoundedRect(sx, slot_y, slot_w, slot_h, 5, 5)

            painter.setPen(QPen(text_secondary))
            painter.setFont(font_header)
            painter.drawText(
                sx, slot_y + 6, slot_w, 16,
                Qt.AlignmentFlag.AlignCenter, f"Frame {i}"
            )

            if page_val is not None:
                painter.setPen(QPen(badge_color if is_active_target else text_primary))
                painter.setFont(font_page)
                painter.drawText(
                    sx, slot_y + 24, slot_w, 32,
                    Qt.AlignmentFlag.AlignCenter, str(page_val)
                )

                painter.setFont(font_sub)
                if is_active_target:
                    if self._is_hit:
                        painter.setPen(QPen(QColor(t["success"])))
                        painter.drawText(
                            sx, slot_y + 57, slot_w, 15,
                            Qt.AlignmentFlag.AlignCenter, "HIT"
                        )
                    elif self._victim_page is not None:
                        painter.setPen(QPen(QColor(t["warning"])))
                        painter.drawText(
                            sx, slot_y + 57, slot_w, 15,
                            Qt.AlignmentFlag.AlignCenter, f"Evict {self._victim_page}"
                        )
                    else:
                        painter.setPen(QPen(QColor(t["accent"])))
                        painter.drawText(
                            sx, slot_y + 57, slot_w, 15,
                            Qt.AlignmentFlag.AlignCenter, "LOADED"
                        )
                else:
                    painter.setPen(QPen(text_secondary))
                    painter.drawText(
                        sx, slot_y + 57, slot_w, 15,
                        Qt.AlignmentFlag.AlignCenter, "Resident"
                    )
            else:
                painter.setPen(QPen(text_secondary))
                painter.setFont(font_header)
                painter.drawText(
                    sx, slot_y + 30, slot_w, 24,
                    Qt.AlignmentFlag.AlignCenter, "—"
                )
                painter.setFont(font_sub)
                painter.drawText(
                    sx, slot_y + 57, slot_w, 15,
                    Qt.AlignmentFlag.AlignCenter, "Empty"
                )

        painter.end()
