"""Navigation item component for the PRIME OS sidebar."""

from typing import Optional
from ui.qt_compat import Signal, Qt, QToolButton, QWidget, QSizePolicy


class NavigationItem(QToolButton):
    """Sidebar navigation item with active state styling and hover transitions."""

    nav_clicked = Signal(str)

    def __init__(self, item_id: str, label: str, icon_symbol: str = "•", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.item_id = item_id
        self.label = label
        self.icon_symbol = icon_symbol
        self._is_active = False

        self.setText(f"{icon_symbol}  {label}")
        self.setProperty("class", "nav_item")
        self.setProperty("active", "false")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.clicked.connect(self._on_clicked)

    def _on_clicked(self) -> None:
        self.nav_clicked.emit(self.item_id)

    @property
    def is_active(self) -> bool:
        return self._is_active

    def set_active(self, active: bool) -> None:
        if self._is_active == active:
            return
        self._is_active = active
        self.setProperty("active", "true" if active else "false")
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()
