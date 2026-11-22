"""Top header component for PRIME OS."""

from typing import Optional
from ui.qt_compat import Signal, Qt, QFrame, QHBoxLayout, QLabel, QPushButton, QWidget, QVBoxLayout
from ui.themes.theme_manager import ThemeManager, ThemeMode


class Header(QFrame):
    """Application top header bar displaying page titles, simulation badge, and theme controls."""

    theme_toggled = Signal(ThemeMode)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("header_frame")
        self._theme_mgr = ThemeManager.get_instance()
        self._setup_ui()
        self._theme_mgr.theme_changed.connect(self._on_theme_changed)

    def _setup_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(24, 8, 24, 8)
        layout.setSpacing(16)

        # Left: Title and subtitle/breadcrumb
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.setContentsMargins(0, 0, 0, 0)

        self.title_label = QLabel("System Dashboard")
        self.title_label.setObjectName("header_title")

        self.desc_label = QLabel("PRIME OS • Educational Operating System Simulator")
        self.desc_label.setObjectName("header_description")

        title_box.addWidget(self.title_label)
        title_box.addWidget(self.desc_label)
        layout.addLayout(title_box)

        layout.addStretch()

        # Right: Simulated Mode Badge
        self.status_badge = QLabel("Simulation Mode: Active")
        self.status_badge.setObjectName("status_badge")
        layout.addWidget(self.status_badge)

        # Right: Theme toggle button
        self.theme_btn = QPushButton()
        self.theme_btn.setObjectName("theme_toggle_btn")
        self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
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
        if mode == ThemeMode.DARK:
            self.theme_btn.setText("☀  Light Mode")
        else:
            self.theme_btn.setText("🌙  Dark Mode")
