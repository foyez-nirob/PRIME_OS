"""TelemetryStrip component grouping StatCards into a hairline-divided horizontal band."""

from typing import List, Optional
from ui.qt_compat import QFrame, QHBoxLayout, QWidget
from ui.components.stat_card import StatCard


class TelemetryStrip(QFrame):
    """Unified horizontal container displaying multiple StatCard cells separated by 1px hairlines."""

    def __init__(self, cards: Optional[List[StatCard]] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setProperty("class", "telemetry_strip")
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)
        self._cards: List[StatCard] = []

        if cards:
            for card in cards:
                self.add_card(card)

    def add_card(self, card: StatCard) -> None:
        """Append a StatCard cell and update hairline separator property on the last item."""
        if self._cards:
            self._cards[-1].setProperty("last", "false")
            self._cards[-1].style().unpolish(self._cards[-1])
            self._cards[-1].style().polish(self._cards[-1])

        card.setProperty("last", "true")
        self._cards.append(card)
        self._layout.addWidget(card, stretch=1)

