"""Unit tests for PRIME OS simulation foundation (Timeline, HistoryManager, Engine)."""

import unittest
from dataclasses import dataclass
from simulation.history import HistoryManager
from simulation.timeline import Timeline
from simulation.engine import SimulationState, BaseSimulationEngine


@dataclass
class MockProcessState:
    pid: int
    pc: int
    state: str


class ConcreteTestEngine(BaseSimulationEngine):
    """Concrete implementation of BaseSimulationEngine for testing."""

    def __init__(self) -> None:
        super().__init__(tick_delay_ms=400)
        self.step_count = 0

    def next_step(self) -> bool:
        self.step_count += 1
        return True

    def previous_step(self) -> bool:
        if self.step_count > 0:
            self.step_count -= 1
            return True
        return False

    def reset(self) -> None:
        self.step_count = 0
        self.state = SimulationState.IDLE


class TestSimulationFoundation(unittest.TestCase):
    """Test suite for simulation history, timeline, and engine lifecycle."""

    def test_timeline_advance_and_rewind(self) -> None:
        """Verify Timeline ticks advance, rewind, and bound at initial tick."""
        timeline = Timeline(initial_tick=0)
        self.assertEqual(timeline.current_tick, 0)

        timeline.advance(5)
        self.assertEqual(timeline.current_tick, 5)

        timeline.rewind(2)
        self.assertEqual(timeline.current_tick, 3)

        # Rewinding past 0 bounds at initial_tick
        timeline.rewind(10)
        self.assertEqual(timeline.current_tick, 0)

        timeline.advance(1)
        self.assertEqual(timeline.current_tick, 1)

        timeline.reset()
        self.assertEqual(timeline.current_tick, 0)

    def test_timeline_invalid_inputs(self) -> None:
        """Verify Timeline rejects negative step values."""
        timeline = Timeline(initial_tick=0)
        with self.assertRaises(ValueError):
            timeline.advance(-1)
        with self.assertRaises(ValueError):
            timeline.rewind(-1)
        with self.assertRaises(ValueError):
            timeline.set_tick(-5)

    def test_history_manager_push_and_restore(self) -> None:
        """Verify HistoryManager saves deep-copies and restores in LIFO order."""
        manager: HistoryManager[MockProcessState] = HistoryManager(max_history=10)
        self.assertFalse(manager.can_undo)
        self.assertEqual(manager.history_depth, 0)

        state1 = MockProcessState(pid=1, pc=100, state="Ready")
        manager.save_state(state1)

        # Mutate local state1 to ensure deep-copy isolation
        state1.pc = 999

        state2 = MockProcessState(pid=1, pc=101, state="Running")
        manager.save_state(state2)

        self.assertTrue(manager.can_undo)
        self.assertEqual(manager.history_depth, 2)

        # Pop state2
        restored2 = manager.restore_previous_state()
        self.assertIsNotNone(restored2)
        assert restored2 is not None
        self.assertEqual(restored2.pc, 101)
        self.assertEqual(restored2.state, "Running")

        # Pop state1
        restored1 = manager.restore_previous_state()
        self.assertIsNotNone(restored1)
        assert restored1 is not None
        self.assertEqual(restored1.pc, 100)  # Preserved original value, not 999
        self.assertEqual(restored1.state, "Ready")

        # Empty stack
        self.assertIsNone(manager.restore_previous_state())
        self.assertFalse(manager.can_undo)

    def test_history_manager_capacity_limit(self) -> None:
        """Verify HistoryManager discards oldest state when exceeding max_history."""
        manager: HistoryManager[int] = HistoryManager(max_history=3)
        manager.save_state(1)
        manager.save_state(2)
        manager.save_state(3)
        manager.save_state(4)

        self.assertEqual(manager.history_depth, 3)
        # Should pop 4, 3, 2; 1 was evicted
        self.assertEqual(manager.restore_previous_state(), 4)
        self.assertEqual(manager.restore_previous_state(), 3)
        self.assertEqual(manager.restore_previous_state(), 2)
        self.assertIsNone(manager.restore_previous_state())

    def test_simulation_engine_lifecycle(self) -> None:
        """Verify simulation engine state transitions and speed clamping."""
        engine = ConcreteTestEngine()
        self.assertEqual(engine.state, SimulationState.IDLE)
        self.assertEqual(engine.tick_delay_ms, 400)

        engine.play()
        self.assertEqual(engine.state, SimulationState.RUNNING)

        engine.pause()
        self.assertEqual(engine.state, SimulationState.PAUSED)

        engine.resume()
        self.assertEqual(engine.state, SimulationState.RUNNING)

        # Test speed clamping between 100ms and 2000ms
        engine.set_speed(50)
        self.assertEqual(engine.tick_delay_ms, 100)

        engine.set_speed(5000)
        self.assertEqual(engine.tick_delay_ms, 2000)

        engine.set_speed(750)
        self.assertEqual(engine.tick_delay_ms, 750)


if __name__ == "__main__":
    unittest.main()
