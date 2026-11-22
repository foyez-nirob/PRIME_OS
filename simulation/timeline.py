"""Discrete timeline manager for PRIME OS simulation cycles."""

from typing import Optional


class Timeline:
    """Tracks discrete simulation time units (cycles/ticks)."""

    def __init__(self, initial_tick: int = 0) -> None:
        self._initial_tick = initial_tick
        self._current_tick = initial_tick

    @property
    def current_tick(self) -> int:
        """Return the current discrete logical tick."""
        return self._current_tick

    def advance(self, steps: int = 1) -> int:
        """Advance time by the specified number of steps."""
        if steps < 0:
            raise ValueError("Steps cannot be negative. Use rewind() instead.")
        self._current_tick += steps
        return self._current_tick

    def rewind(self, steps: int = 1) -> int:
        """Rewind time by the specified number of steps, bounded at initial_tick."""
        if steps < 0:
            raise ValueError("Steps cannot be negative.")
        self._current_tick = max(self._initial_tick, self._current_tick - steps)
        return self._current_tick

    def reset(self) -> int:
        """Reset the timeline back to its initial tick."""
        self._current_tick = self._initial_tick
        return self._current_tick

    def set_tick(self, tick: int) -> None:
        """Directly set the timeline to a specific tick value."""
        if tick < self._initial_tick:
            raise ValueError(f"Tick {tick} cannot precede initial tick {self._initial_tick}.")
        self._current_tick = tick
