"""Navigation item component for the PRIME OS sidebar."""

from typing import Optional
from ui.qt_compat import Signal, Qt, QToolButton, QWidget, QSizePolicy, QSize
from ui.components.icons import render_icon
from ui.themes.theme_manager import ThemeManager


class NavigationItem(QToolButton):
    """Sidebar navigation item with monochrome vector icon, active indicator rail, and theme sync."""

    nav_clicked = Signal(str)

    def __init__(self, item_id: str, label: str, icon_symbol: str = "dashboard", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.item_id = item_id
        self.label = label
        self.icon_symbol = icon_symbol
        self._is_active = False
        self._theme_mgr = ThemeManager.get_instance()

        self.setText(f"  {label}")
        self.setProperty("class", "nav_item")
        self.setProperty("active", "false")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        if hasattr(self, "setIconSize"):
            self.setIconSize(QSize(15, 15))
        self.clicked.connect(self._on_clicked)
        self._theme_mgr.theme_changed.connect(lambda _mode: self._refresh_icon())
        self._refresh_icon()

    def _refresh_icon(self) -> None:
        if not hasattr(self, "setIcon"):
            return
        tokens = self._theme_mgr.tokens
        col = tokens["accent"] if self._is_active else tokens["text_secondary"]
        self.setIcon(render_icon(self.icon_symbol, color=col, size=15))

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
        self._refresh_icon()
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()
