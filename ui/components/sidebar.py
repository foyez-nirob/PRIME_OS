"""Sidebar navigation component for PRIME OS."""

from typing import Dict, Optional
from ui.qt_compat import (
    Signal, Qt, QFrame, QVBoxLayout, QLabel, QScrollArea, QWidget, QHBoxLayout
)
from ui.components.navigation_item import NavigationItem


class Sidebar(QFrame):
    """Application left sidebar rail with editorial brand lockup, 10 module links, and session footer."""

    page_selected = Signal(str)

    MODULE_ITEMS = [
        ("dashboard", "Dashboard", "dashboard"),
        ("process", "Process Management", "process"),
        ("cpu", "CPU Scheduling", "cpu"),
        ("memory", "Memory Management", "memory"),
        ("virtual_memory", "Virtual Memory", "vm"),
        ("deadlock", "Deadlock Avoidance", "deadlock"),
        ("file_system", "File System", "filesystem"),
        ("disk", "Disk Scheduling", "disk"),
        ("security", "Protection & Security", "security"),
        ("shell", "Command-Line Shell", "shell"),
    ]

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("sidebar_frame")
        self._nav_items: Dict[str, NavigationItem] = {}
        self._active_page: str = "dashboard"
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 14, 10, 12)
        layout.setSpacing(10)

        brand_container = QWidget()
        brand_layout = QVBoxLayout(brand_container)
        brand_layout.setContentsMargins(6, 2, 6, 4)
        brand_layout.setSpacing(2)

        brand_top = QHBoxLayout()
        brand_top.setContentsMargins(0, 0, 0, 0)
        brand_top.setSpacing(6)

        brand_title = QLabel("PRIME OS")
        brand_title.setObjectName("sidebar_brand_title")
        brand_top.addWidget(brand_title)

        version_pill = QLabel("v1.0")
        version_pill.setObjectName("sidebar_version_pill")
        brand_top.addWidget(version_pill)
        brand_top.addStretch()

        brand_subtitle = QLabel("User-Space OS Simulator")
        brand_subtitle.setObjectName("sidebar_brand_subtitle")

        brand_layout.addLayout(brand_top)
        brand_layout.addWidget(brand_subtitle)
        layout.addWidget(brand_container)

        divider = QFrame()
        divider.setObjectName("sidebar_divider")
        divider.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(divider)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        nav_container = QWidget()
        nav_layout = QVBoxLayout(nav_container)
        nav_layout.setContentsMargins(0, 2, 0, 2)
        nav_layout.setSpacing(2)

        for item_id, label, icon in self.MODULE_ITEMS:
            item = NavigationItem(item_id=item_id, label=label, icon_symbol=icon)
            item.nav_clicked.connect(self._on_item_clicked)
            self._nav_items[item_id] = item
            nav_layout.addWidget(item)

        nav_layout.addStretch()
        scroll_area.setWidget(nav_container)
        layout.addWidget(scroll_area)

        footer_card = QFrame()
        footer_card.setObjectName("sidebar_footer")
        footer_layout = QVBoxLayout(footer_card)
        footer_layout.setContentsMargins(10, 7, 10, 7)
        footer_layout.setSpacing(2)

        self.footer_label = QLabel("● KERNEL: USER-SPACE")
        self.footer_label.setObjectName("sidebar_footer_title")
        self.footer_sub = QLabel("SESSION: student1")
        self.footer_sub.setObjectName("sidebar_footer_sub")

        footer_layout.addWidget(self.footer_label)
        footer_layout.addWidget(self.footer_sub)
        layout.addWidget(footer_card)

        self.set_active_page("dashboard")

    def set_session_user(self, username: str) -> None:
        """Reflect active simulated SecurityManager user in sidebar footer."""
        self.footer_sub.setText(f"SESSION: {username}")

    def _on_item_clicked(self, item_id: str) -> None:
        self.set_active_page(item_id)
        self.page_selected.emit(item_id)

    def set_active_page(self, page_id: str) -> None:
        """Set the active page and update item active styling."""
        self._active_page = page_id
        for pid, item in self._nav_items.items():
            item.set_active(pid == page_id)
