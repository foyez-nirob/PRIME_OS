"""Physical Page Frame visualization widget for Virtual Memory in PRIME OS."""

from typing import List, Optional
from ui.qt_compat import (
    QWidget, Qt, QPainter, QColor, QPen, QBrush, QFont, QSizePolicy
)
from ui.themes.theme_manager import ThemeManager


class PageFrameWidget(QWidget):
    """Vector-rendered interactive visualizer for physical memory page frame slots."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(130)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._frame_count: int = 3
        self._frames: List[Optional[int]] = [None] * 3
        self._highlighted_frame: Optional[int] = None
        self._is_hit: bool = False
        self._victim_page: Optional[int] = None
        self._status_summary: str = "Ready. Configure sequence and run simulation."
        self._theme_mgr = ThemeManager.get_instance()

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
        # Pad with None if frames list is shorter than frame_count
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
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        is_dark = self._theme_mgr.is_dark

        bg_card = QColor("#1E293B" if is_dark else "#FFFFFF")
        border_card = QColor("#334155" if is_dark else "#E2E8F0")
        text_primary = QColor("#F8FAFC" if is_dark else "#0F172A")
        text_secondary = QColor("#94A3B8" if is_dark else "#64748B")

        # Container card
        painter.setPen(QPen(border_card, 1))
        painter.setBrush(QBrush(bg_card))
        painter.drawRoundedRect(1, 1, w - 2, h - 2, 8, 8)

        # Header summary text
        font_status = QFont("Inter", 10)
        font_status.setBold(True)
        painter.setFont(font_status)
        painter.setPen(QPen(text_primary))
        painter.drawText(20, 12, w - 40, 20, Qt.AlignmentFlag.AlignLeft, self._status_summary)

        # Frame slots row
        slot_y = 38
        slot_h = 76
        pad_x = 20
        total_slots = self._frame_count
        spacing = 14

        available_w = w - (2 * pad_x) - ((total_slots - 1) * spacing)
        slot_w = min(110, max(60, available_w // total_slots))

        start_x = pad_x

        font_header = QFont("Inter", 9)
        font_header.setBold(True)
        font_page = QFont("Inter", 18)
        font_page.setBold(True)
        font_sub = QFont("Inter", 8)

        for i in range(total_slots):
            sx = start_x + (i * (slot_w + spacing))
            page_val = self._frames[i] if i < len(self._frames) else None

            is_active_target = (i == self._highlighted_frame)

            # Slot styling
            if is_active_target:
                if self._is_hit:
                    # Emerald Green for Page Hit
                    border_color = QColor("#10B981")
                    slot_bg = QColor("#064E3B" if is_dark else "#ECFDF5")
                    badge_color = QColor("#10B981")
                else:
                    # Blue or Amber/Rose for Fault
                    border_color = QColor("#F59E0B" if self._victim_page is not None else "#0EA5E9")
                    slot_bg = QColor("#451A03" if is_dark and self._victim_page is not None else "#FFFBEB" if self._victim_page is not None else "#0C4A6E" if is_dark else "#F0F9FF")
                    badge_color = border_color
                pen = QPen(border_color, 2)
            else:
                border_color = QColor("#475569" if is_dark else "#E2E8F0")
                slot_bg = QColor("#0F172A" if is_dark else "#F8FAFC")
                pen = QPen(border_color, 1)
                badge_color = QColor("#4F46E5")

            painter.setPen(pen)
            painter.setBrush(QBrush(slot_bg))
            painter.drawRoundedRect(sx, slot_y, slot_w, slot_h, 6, 6)

            # Slot Frame Header: e.g. "Frame 0"
            painter.setPen(QPen(text_secondary))
            painter.setFont(font_header)
            painter.drawText(sx, slot_y + 6, slot_w, 16, Qt.AlignmentFlag.AlignCenter, f"Frame {i}")

            # Page Value
            if page_val is not None:
                painter.setPen(QPen(badge_color if is_active_target else text_primary))
                painter.setFont(font_page)
                painter.drawText(sx, slot_y + 24, slot_w, 32, Qt.AlignmentFlag.AlignCenter, str(page_val))

                # Subtext status
                painter.setFont(font_sub)
                if is_active_target:
                    if self._is_hit:
                        painter.setPen(QPen(QColor("#10B981")))
                        painter.drawText(sx, slot_y + 56, slot_w, 14, Qt.AlignmentFlag.AlignCenter, "HIT")
                    elif self._victim_page is not None:
                        painter.setPen(QPen(QColor("#F59E0B")))
                        painter.drawText(sx, slot_y + 56, slot_w, 14, Qt.AlignmentFlag.AlignCenter, f"Evicted {self._victim_page}")
                    else:
                        painter.setPen(QPen(QColor("#0EA5E9")))
                        painter.drawText(sx, slot_y + 56, slot_w, 14, Qt.AlignmentFlag.AlignCenter, "LOADED")
                else:
                    painter.setPen(QPen(text_secondary))
                    painter.drawText(sx, slot_y + 56, slot_w, 14, Qt.AlignmentFlag.AlignCenter, "Resident")
            else:
                # Empty Frame
                painter.setPen(QPen(text_secondary))
                painter.setFont(font_header)
                painter.drawText(sx, slot_y + 30, slot_w, 24, Qt.AlignmentFlag.AlignCenter, "—")
                painter.setFont(font_sub)
                painter.drawText(sx, slot_y + 56, slot_w, 14, Qt.AlignmentFlag.AlignCenter, "Empty")

        painter.end()
