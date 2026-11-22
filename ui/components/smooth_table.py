"""SmoothTableWidget extending QTableWidget to enable smooth page scrolling in PRIME OS."""

from typing import Optional
from ui.qt_compat import QTableWidget, QWidget, QScrollArea, Qt, PYSIDE_AVAILABLE

if PYSIDE_AVAILABLE:
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtCore import QEvent


class SmoothTableWidget(QTableWidget):
    """QTableWidget that forwards wheel events to parent QScrollArea when at boundaries or not scrollable."""

    def __init__(self, rows: int = 0, columns: int = 0, parent: Optional[QWidget] = None) -> None:
        super().__init__(rows, columns, parent)

    def viewportEvent(self, event: object) -> bool:
        """Forward wheel events to ancestor QScrollArea when table is not scrollable in delta direction."""
        if PYSIDE_AVAILABLE and hasattr(event, "type") and event.type() == QEvent.Type.Wheel:
            vsb = self.verticalScrollBar()
            delta = event.angleDelta().y() if hasattr(event, "angleDelta") else 0
            # If table is not vertically scrollable or at boundary, forward to outer scroll area
            if vsb is None or vsb.maximum() == 0 or (delta < 0 and vsb.value() >= vsb.maximum()) or (delta > 0 and vsb.value() <= vsb.minimum()):
                p = self.parent()
                while p is not None:
                    if isinstance(p, QScrollArea):
                        p.wheelEvent(event)
                        return True
                    p = p.parent()
        return super().viewportEvent(event)

    def wheelEvent(self, event: object) -> None:
        """Handle wheel event and forward when boundary is reached."""
        if PYSIDE_AVAILABLE and hasattr(event, "angleDelta"):
            vsb = self.verticalScrollBar()
            delta = event.angleDelta().y()
            if vsb is None or vsb.maximum() == 0 or (delta < 0 and vsb.value() >= vsb.maximum()) or (delta > 0 and vsb.value() <= vsb.minimum()):
                p = self.parent()
                while p is not None:
                    if isinstance(p, QScrollArea):
                        p.wheelEvent(event)
                        return
                    p = p.parent()
        super().wheelEvent(event)
