"""Top utility header component for PRIME OS."""

from typing import Optional
from ui.qt_compat import Signal, Qt, QFrame, QHBoxLayout, QLabel, QPushButton, QWidget, QSize
from ui.components.icons import render_icon
from ui.themes.theme_manager import ThemeManager, ThemeMode


class Header(QFrame):
    """Minimal 48px utility bar displaying active page title, descriptor, simulation badge, and theme switcher."""

    theme_toggled = Signal(ThemeMode)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("header_frame")
        self._theme_mgr = ThemeManager.get_instance()
        self._setup_ui()
        self._theme_mgr.theme_changed.connect(self._on_theme_changed)

    def _setup_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 6, 20, 6)
        layout.setSpacing(10)

        self.title_label = QLabel("System Dashboard")
        self.title_label.setObjectName("header_title")
        layout.addWidget(self.title_label)

        sep = QLabel("·")
        sep.setProperty("class", "muted_text")
        layout.addWidget(sep)

        self.desc_label = QLabel("PRIME OS — User-Space Operating System Simulator")
        self.desc_label.setObjectName("header_description")
        layout.addWidget(self.desc_label, stretch=1)

        self.status_badge = QLabel("SIMULATED")
        self.status_badge.setObjectName("status_badge")
        layout.addWidget(self.status_badge)

        self.theme_btn = QPushButton()
        self.theme_btn.setObjectName("theme_toggle_btn")
        self.theme_btn.setMinimumWidth(78)
        self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        if hasattr(self.theme_btn, "setIconSize"):
            self.theme_btn.setIconSize(QSize(14, 14))
        self._update_theme_btn_text(self._theme_mgr.current_mode)
        self.theme_btn.clicked.connect(self._on_toggle_theme)
        layout.addWidget(self.theme_btn)

    def set_page_info(self, title: str, description: str) -> None:
        """Update header title and description."""
        self.title_label.setText(title)
        self.desc_label.setText(description)

    def _on_toggle_theme(self) -> None:
        new_mode = self._theme_mgr.toggle_theme()
        self.theme_toggled.emit(new_mode)

    def _on_theme_changed(self, mode: ThemeMode) -> None:
        self._update_theme_btn_text(mode)

    def _update_theme_btn_text(self, mode: ThemeMode) -> None:
        icon_col = self._theme_mgr.tokens["text_primary"]
        if mode == ThemeMode.DARK:
            self.theme_btn.setText(" Light")
            if hasattr(self.theme_btn, "setIcon"):
                self.theme_btn.setIcon(render_icon("sun", color=icon_col, size=14))
        else:
            self.theme_btn.setText(" Dark")
            if hasattr(self.theme_btn, "setIcon"):
                self.theme_btn.setIcon(render_icon("moon", color=icon_col, size=14))
