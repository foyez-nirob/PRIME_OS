"""Sidebar navigation component for PRIME OS."""

from typing import Dict, Optional
from ui.qt_compat import (
    Signal, Qt, QFrame, QVBoxLayout, QLabel, QScrollArea, QWidget, QHBoxLayout, QSizePolicy
)
from ui.components.navigation_item import NavigationItem


class Sidebar(QFrame):
    """Application left sidebar with branding, navigation items for all 10 modules, and status."""

    page_selected = Signal(str)

    MODULE_ITEMS = [
        ("dashboard", "Dashboard", "📊"),
        ("process", "Process Management", "⚙"),
        ("cpu", "CPU Scheduling", "⚡"),
        ("memory", "Memory Management", "💾"),
        ("virtual_memory", "Virtual Memory", "📄"),
        ("deadlock", "Deadlock Avoidance", "🔒"),
        ("file_system", "File System", "📁"),
        ("disk", "Disk Scheduling", "💿"),
        ("security", "Protection & Security", "🛡"),
        ("shell", "Command-Line Shell", "💻"),
    ]

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("sidebar_frame")
        self._nav_items: Dict[str, NavigationItem] = {}
        self._active_page: str = "dashboard"
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(12)

        # Brand header
        brand_container = QWidget()
        brand_layout = QVBoxLayout(brand_container)
        brand_layout.setContentsMargins(8, 4, 8, 8)
        brand_layout.setSpacing(2)

        brand_title = QLabel("PRIME OS")
        brand_title.setObjectName("sidebar_brand_title")

        brand_subtitle = QLabel("OS Simulator • Educational")
        brand_subtitle.setObjectName("sidebar_brand_subtitle")

        brand_layout.addWidget(brand_title)
        brand_layout.addWidget(brand_subtitle)
        layout.addWidget(brand_container)

        # Divider
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setFrameShadow(QFrame.Shadow.Plain)
        divider.setStyleSheet("color: #E2E8F0; background-color: #E2E8F0; max-height: 1px;")
        layout.addWidget(divider)

        # Scrollable Nav Items area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        nav_container = QWidget()
        nav_layout = QVBoxLayout(nav_container)
        nav_layout.setContentsMargins(0, 4, 0, 4)
        nav_layout.setSpacing(4)

        for item_id, label, icon in self.MODULE_ITEMS:
            item = NavigationItem(item_id=item_id, label=label, icon_symbol=icon)
            item.nav_clicked.connect(self._on_item_clicked)
            self._nav_items[item_id] = item
            nav_layout.addWidget(item)

        nav_layout.addStretch()
        scroll_area.setWidget(nav_container)
        layout.addWidget(scroll_area)

        # Footer Status Card
        footer_card = QFrame()
        footer_card.setObjectName("status_badge")
        footer_layout = QVBoxLayout(footer_card)
        footer_layout.setContentsMargins(8, 8, 8, 8)
        footer_layout.setSpacing(2)

        footer_label = QLabel("Educational Simulator")
        footer_label.setStyleSheet("font-size: 11px; font-weight: 600;")
        footer_sub = QLabel("Runs in user-space")
        footer_sub.setStyleSheet("font-size: 10px; opacity: 0.8;")

        footer_layout.addWidget(footer_label)
        footer_layout.addWidget(footer_sub)
        layout.addWidget(footer_card)

        # Set default active
        self.set_active_page("dashboard")

    def _on_item_clicked(self, item_id: str) -> None:
        self.set_active_page(item_id)
        self.page_selected.emit(item_id)

    def set_active_page(self, page_id: str) -> None:
        """Set the active page and update item active styling."""
        self._active_page = page_id
        for pid, item in self._nav_items.items():
            item.set_active(pid == page_id)
