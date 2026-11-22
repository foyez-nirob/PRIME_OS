"""Simulation engine interface and lifecycle states for PRIME OS."""

from abc import ABC, abstractmethod
from enum import Enum, auto
from typing import Optional


class SimulationState(Enum):
    """Lifecycle states of the simulation engine."""
    IDLE = auto()
    READY = auto()
    RUNNING = auto()
    PAUSED = auto()
    COMPLETED = auto()


class BaseSimulationEngine(ABC):
    """Abstract base class defining the uniform simulation lifecycle contract."""

    def __init__(self, tick_delay_ms: int = 500) -> None:
        self.state = SimulationState.IDLE
        self.tick_delay_ms = tick_delay_ms

    @abstractmethod
    def next_step(self) -> bool:
        """Execute one discrete step forward. Return True if step executed, False if finished."""
        pass

    @abstractmethod
    def previous_step(self) -> bool:
        """Restore previous state from history stack. Return True if restored, False if unavailable."""
        pass

    @abstractmethod
    def reset(self) -> None:
        """Reset the simulation back to initial baseline state."""
        pass

    def play(self) -> None:
        """Start automatic continuous execution."""
        self.state = SimulationState.RUNNING

    def pause(self) -> None:
        """Pause continuous execution without losing state."""
        self.state = SimulationState.PAUSED

    def resume(self) -> None:
        """Resume execution from paused state."""
        self.state = SimulationState.RUNNING

    def set_speed(self, delay_ms: int) -> None:
        """Set the tick interval in milliseconds (clamped between 100ms and 2000ms)."""
        self.tick_delay_ms = max(100, min(2000, delay_ms))
