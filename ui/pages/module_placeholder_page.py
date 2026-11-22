"""Reusable module placeholder page for unfinished modules in PRIME OS."""

from typing import List, Optional
from ui.qt_compat import (
    QWidget, QVBoxLayout, QLabel, QFrame, QHBoxLayout, QScrollArea, QSizePolicy
)


class ModulePlaceholderPage(QWidget):
    """Placeholder page for pending operating system simulation modules."""

    def __init__(
        self,
        module_id: str,
        title: str,
        icon: str,
        description: str,
        planned_algorithms: List[str],
        visualization_type: str,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.module_id = module_id
        self.title = title
        self.icon = icon
        self.description = description
        self.planned_algorithms = planned_algorithms
        self.visualization_type = visualization_type
        self._setup_ui()

    def _setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(20)

        # Header Section
        header_card = QFrame()
        header_card.setProperty("class", "content_card")
        header_layout = QVBoxLayout(header_card)
        header_layout.setContentsMargins(20, 20, 20, 20)
        header_layout.setSpacing(10)

        # Title Row
        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)

        title_label = QLabel(f"{self.icon}  {self.title}")
        title_label.setObjectName("page_heading")
        top_row.addWidget(title_label)

        top_row.addStretch()

        badge = QLabel("Architecture Defined • Implementation Pending")
        badge.setObjectName("badge_pending")
        top_row.addWidget(badge)

        header_layout.addLayout(top_row)

        desc_label = QLabel(self.description)
        desc_label.setObjectName("page_subheading")
        desc_label.setWordWrap(True)
        header_layout.addWidget(desc_label)

        main_layout.addWidget(header_card)

        # Specifications and Blueprint Grid
        grid_container = QWidget()
        grid_layout = QHBoxLayout(grid_container)
        grid_layout.setContentsMargins(0, 0, 0, 0)
        grid_layout.setSpacing(16)

        # Left Column: Planned Algorithms
        left_card = QFrame()
        left_card.setProperty("class", "content_card")
        left_layout = QVBoxLayout(left_card)
        left_layout.setContentsMargins(18, 18, 18, 18)
        left_layout.setSpacing(12)

        left_title = QLabel("Planned Core Algorithms")
        left_title.setStyleSheet("font-size: 14px; font-weight: 700;")
        left_layout.addWidget(left_title)

        for algo in self.planned_algorithms:
            item_row = QHBoxLayout()
            bullet = QLabel("✓")
            bullet.setStyleSheet("color: #4F46E5; font-weight: 700; font-size: 14px;")
            bullet.setFixedWidth(16)
            text = QLabel(algo)
            text.setStyleSheet("font-size: 13px;")
            text.setWordWrap(True)
            item_row.addWidget(bullet)
            item_row.addWidget(text)
            left_layout.addLayout(item_row)

        left_layout.addStretch()
        grid_layout.addWidget(left_card)

        # Right Column: Visualization & Status
        right_card = QFrame()
        right_card.setProperty("class", "content_card")
        right_layout = QVBoxLayout(right_card)
        right_layout.setContentsMargins(18, 18, 18, 18)
        right_layout.setSpacing(12)

        right_title = QLabel("Visualization Blueprint")
        right_title.setStyleSheet("font-size: 14px; font-weight: 700;")
        right_layout.addWidget(right_title)

        viz_type_label = QLabel(f"<b>Target Visualizer:</b> {self.visualization_type}")
        viz_type_label.setStyleSheet("font-size: 13px;")
        right_layout.addWidget(viz_type_label)

        notice_box = QFrame()
        notice_box.setObjectName("status_badge")
        notice_layout = QVBoxLayout(notice_box)
        notice_layout.setContentsMargins(12, 12, 12, 12)
        notice_layout.setSpacing(6)

        notice_title = QLabel("Simulation Integrity Notice")
        notice_title.setStyleSheet("font-size: 12px; font-weight: 700;")
        notice_body = QLabel(
            "In strict accordance with AGENTS.md, this module will implement authentic "
            "OS algorithms in upcoming phases. Fake or mock execution results are prohibited."
        )
        notice_body.setStyleSheet("font-size: 11px;")
        notice_body.setWordWrap(True)

        notice_layout.addWidget(notice_title)
        notice_layout.addWidget(notice_body)
        right_layout.addWidget(notice_box)

        right_layout.addStretch()
        grid_layout.addWidget(right_card)

        main_layout.addWidget(grid_container)
        main_layout.addStretch()
