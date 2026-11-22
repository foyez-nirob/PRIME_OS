"""State history manager for time-travel simulation in PRIME OS.

Enables authentic state restoration on 'previous_step' by maintaining
a stack of deep-copied state snapshots.
"""

from copy import deepcopy
from typing import Generic, List, Optional, TypeVar

T = TypeVar("T")


class HistoryManager(Generic[T]):
    """Manages historical state snapshots for reversible time-travel simulation."""

    def __init__(self, max_history: int = 1000) -> None:
        self.max_history = max_history
        self._history: List[T] = []

    def save_state(self, state: T) -> None:
        """Save a deep-copy of the current state onto the history stack."""
        if len(self._history) >= self.max_history:
            self._history.pop(0)
        self._history.append(deepcopy(state))

    def restore_previous_state(self) -> Optional[T]:
        """Pop and return the most recent previous state, or None if empty."""
        if not self._history:
            return None
        return self._history.pop()

    @property
    def can_undo(self) -> bool:
        """Return True if at least one historical state is available."""
        return len(self._history) > 0

    @property
    def history_depth(self) -> int:
        """Return the number of stored historical states."""
        return len(self._history)

    def clear(self) -> None:
        """Clear all stored state history."""
        self._history.clear()
