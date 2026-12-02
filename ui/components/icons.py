"""Monochrome 1.5px stroke vector icon engine for PRIME OS.

Renders crisp Retina-ready geometric icons via QPainter with zero emoji or
external bitmap dependencies. Automatically adapts colors via ThemeManager.
"""

from typing import Optional
from ui.qt_compat import (
    Qt, QIcon, QPixmap, QPainter, QColor, QPen, QPainterPath, QRectF, QLineF, PYSIDE_AVAILABLE
)
from ui.themes.theme_manager import ThemeManager


def render_icon(name: str, color: Optional[str] = None, size: int = 16) -> QIcon:
    """Render a crisp monochrome vector QIcon for the given symbol name."""
    if not PYSIDE_AVAILABLE:
        return QIcon()

    if color is None:
        color = ThemeManager.get_instance().tokens["text_secondary"]

    dpr = 2
    px = size * dpr
    pixmap = QPixmap(px, px)
    pixmap.fill(Qt.GlobalColor.transparent if hasattr(Qt, "GlobalColor") else QColor(0, 0, 0, 0))
    if hasattr(pixmap, "setDevicePixelRatio"):
        pixmap.setDevicePixelRatio(dpr)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    pen = QPen(QColor(color), 1.45)
    if hasattr(Qt, "PenCapStyle"):
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    if hasattr(Qt, "BrushStyle"):
        painter.setBrush(Qt.BrushStyle.NoBrush)

    painter.scale(size / 16.0, size / 16.0)
    _draw_glyph(painter, name)
    painter.end()

    return QIcon(pixmap)


def _draw_glyph(p: QPainter, name: str) -> None:
    """Draw normalized 16x16 geometric stroke vector paths using QLineF / QRectF."""
    if name == "dashboard":
        p.drawRoundedRect(QRectF(2.2, 2.2, 5.0, 5.0), 1.0, 1.0)
        p.drawRoundedRect(QRectF(8.8, 2.2, 5.0, 3.2), 1.0, 1.0)
        p.drawRoundedRect(QRectF(8.8, 7.0, 5.0, 6.8), 1.0, 1.0)
        p.drawRoundedRect(QRectF(2.2, 8.8, 5.0, 5.0), 1.0, 1.0)

    elif name == "process":
        p.drawRoundedRect(QRectF(5.5, 2.0, 5.0, 3.5), 1.0, 1.0)
        p.drawRoundedRect(QRectF(2.0, 10.5, 4.8, 3.5), 1.0, 1.0)
        p.drawRoundedRect(QRectF(9.2, 10.5, 4.8, 3.5), 1.0, 1.0)
        p.drawLine(QLineF(8.0, 5.5, 8.0, 8.0))
        p.drawLine(QLineF(4.4, 8.0, 11.6, 8.0))
        p.drawLine(QLineF(4.4, 8.0, 4.4, 10.5))
        p.drawLine(QLineF(11.6, 8.0, 11.6, 10.5))

    elif name == "cpu":
        p.drawRoundedRect(QRectF(4.2, 4.2, 7.6, 7.6), 1.2, 1.2)
        p.drawRoundedRect(QRectF(6.4, 6.4, 3.2, 3.2), 0.5, 0.5)
        for pos in (6.0, 10.0):
            p.drawLine(QLineF(pos, 2.0, pos, 4.0))
            p.drawLine(QLineF(pos, 12.0, pos, 14.0))
            p.drawLine(QLineF(2.0, pos, 4.0, pos))
            p.drawLine(QLineF(12.0, pos, 14.0, pos))

    elif name == "memory":
        p.drawRoundedRect(QRectF(2.0, 4.5, 12.0, 7.0), 1.2, 1.2)
        p.drawLine(QLineF(6.0, 5.0, 6.0, 11.0))
        p.drawLine(QLineF(10.0, 5.0, 10.0, 11.0))

    elif name == "vm":
        p.drawRoundedRect(QRectF(2.5, 2.5, 8.5, 10.0), 1.2, 1.2)
        path = QPainterPath()
        path.moveTo(5.5, 14.0)
        path.lineTo(13.0, 14.0)
        path.lineTo(13.0, 5.0)
        p.drawPath(path)

    elif name == "deadlock":
        p.drawRoundedRect(QRectF(3.2, 7.0, 9.6, 6.8), 1.4, 1.4)
        path = QPainterPath()
        path.moveTo(5.2, 7.0)
        path.lineTo(5.2, 5.0)
        path.arcTo(QRectF(5.2, 2.3, 5.6, 5.4), 180, -180)
        path.lineTo(10.8, 7.0)
        p.drawPath(path)

    elif name in ("filesystem", "folder"):
        path = QPainterPath()
        path.moveTo(2.0, 4.0)
        path.lineTo(6.2, 4.0)
        path.lineTo(7.6, 5.6)
        path.lineTo(14.0, 5.6)
        path.lineTo(14.0, 13.0)
        path.lineTo(2.0, 13.0)
        path.closeSubpath()
        p.drawPath(path)

    elif name == "file":
        path = QPainterPath()
        path.moveTo(3.5, 2.2)
        path.lineTo(9.8, 2.2)
        path.lineTo(12.5, 5.0)
        path.lineTo(12.5, 13.8)
        path.lineTo(3.5, 13.8)
        path.closeSubpath()
        p.drawPath(path)
        p.drawLine(QLineF(9.5, 2.2, 9.5, 5.2))
        p.drawLine(QLineF(9.5, 5.2, 12.5, 5.2))

    elif name == "disk":
        p.drawEllipse(QRectF(2.2, 2.2, 11.6, 11.6))
        p.drawEllipse(QRectF(6.2, 6.2, 3.6, 3.6))
        p.drawLine(QLineF(8.0, 8.0, 12.0, 5.0))

    elif name == "security":
        path = QPainterPath()
        path.moveTo(8.0, 2.0)
        path.lineTo(13.2, 4.0)
        path.lineTo(13.2, 8.2)
        path.quadTo(13.2, 12.2, 8.0, 14.2)
        path.quadTo(2.8, 12.2, 2.8, 8.2)
        path.lineTo(2.8, 4.0)
        path.closeSubpath()
        p.drawPath(path)

    elif name in ("shell", "terminal"):
        p.drawRoundedRect(QRectF(2.0, 2.8, 12.0, 10.4), 1.5, 1.5)
        path = QPainterPath()
        path.moveTo(4.6, 6.2)
        path.lineTo(6.8, 8.0)
        path.lineTo(4.6, 9.8)
        p.drawPath(path)
        p.drawLine(QLineF(8.0, 10.0, 11.0, 10.0))

    elif name == "sun":
        p.drawEllipse(QRectF(5.2, 5.2, 5.6, 5.6))
        for x1, y1, x2, y2 in [
            (8.0, 1.8, 8.0, 3.3), (8.0, 12.7, 8.0, 14.2),
            (1.8, 8.0, 3.3, 8.0), (12.7, 8.0, 14.2, 8.0),
            (3.6, 3.6, 4.6, 4.6), (11.4, 11.4, 12.4, 12.4),
            (12.4, 3.6, 11.4, 4.6), (4.6, 11.4, 3.6, 12.4),
        ]:
            p.drawLine(QLineF(x1, y1, x2, y2))

    elif name == "moon":
        path = QPainterPath()
        path.moveTo(10.8, 2.6)
        path.arcTo(QRectF(2.4, 2.4, 11.2, 11.2), 70, 220)
        path.quadTo(7.5, 9.8, 10.8, 2.6)
        p.drawPath(path)

    elif name == "play":
        path = QPainterPath()
        path.moveTo(4.5, 3.2)
        path.lineTo(12.5, 8.0)
        path.lineTo(4.5, 12.8)
        path.closeSubpath()
        p.drawPath(path)

    elif name == "pause":
        p.drawLine(QLineF(5.0, 3.0, 5.0, 13.0))
        p.drawLine(QLineF(11.0, 3.0, 11.0, 13.0))

    elif name == "step_fwd":
        path = QPainterPath()
        path.moveTo(3.5, 3.5)
        path.lineTo(9.5, 8.0)
        path.lineTo(3.5, 12.5)
        path.closeSubpath()
        p.drawPath(path)
        p.drawLine(QLineF(12.0, 3.0, 12.0, 13.0))

    elif name == "step_back":
        p.drawLine(QLineF(4.0, 3.0, 4.0, 13.0))
        path = QPainterPath()
        path.moveTo(12.5, 3.5)
        path.lineTo(6.5, 8.0)
        path.lineTo(12.5, 12.5)
        path.closeSubpath()
        p.drawPath(path)

    elif name == "reset":
        path = QPainterPath()
        path.arcTo(QRectF(3.0, 3.0, 10.0, 10.0), 45, 270)
        p.drawPath(path)
        p.drawLine(QLineF(11.0, 3.0, 13.0, 5.0))
        p.drawLine(QLineF(13.0, 3.0, 11.0, 5.0))

    elif name == "plus":
        p.drawLine(QLineF(8.0, 3.0, 8.0, 13.0))
        p.drawLine(QLineF(3.0, 8.0, 13.0, 8.0))

    elif name == "check":
        path = QPainterPath()
        path.moveTo(3.2, 8.4)
        path.lineTo(6.6, 11.8)
        path.lineTo(13.0, 4.4)
        p.drawPath(path)

    else:
        p.drawRoundedRect(QRectF(3.5, 3.5, 9.0, 9.0), 2.0, 2.0)
