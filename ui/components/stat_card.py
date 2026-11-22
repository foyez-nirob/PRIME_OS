"""StatCard reusable component for displaying metrics in PRIME OS."""

from typing import Optional
from ui.qt_compat import Qt, QFrame, QLabel, QVBoxLayout, QWidget, QHBoxLayout


class StatCard(QFrame):
    """Reusable statistical card with title, large metric value, and subtitle."""

    def __init__(
        self,
        title: str,
        value: str,
        subtitle: str = "",
        tag: str = "",
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.setProperty("class", "stat_card")
        self._setup_ui(title, value, subtitle, tag)

    def _setup_ui(self, title: str, value: str, subtitle: str, tag: str) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(4)

        # Header row: Title and optional Tag
        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("card_title")
        top_row.addWidget(self.title_label)

        if tag:
            top_row.addStretch()
            self.tag_label = QLabel(tag)
            self.tag_label.setObjectName("status_badge")
            top_row.addWidget(self.tag_label)

        layout.addLayout(top_row)

        # Value
        self.value_label = QLabel(value)
        self.value_label.setObjectName("card_value")
        layout.addWidget(self.value_label)

        # Subtitle
        if subtitle:
            self.subtitle_label = QLabel(subtitle)
            self.subtitle_label.setObjectName("card_subtitle")
            layout.addWidget(self.subtitle_label)

        layout.addStretch()

    def set_value(self, value: str) -> None:
        """Update the displayed value."""
        self.value_label.setText(value)

    def set_subtitle(self, subtitle: str) -> None:
        """Update the subtitle."""
        if hasattr(self, "subtitle_label"):
            self.subtitle_label.setText(subtitle)
