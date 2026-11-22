"""Theme manager for PRIME OS.

Handles light/dark theme switching, QSS stylesheet loading,
and centralized design token management.
"""

from enum import Enum
from pathlib import Path
from typing import Dict, Optional, Any

try:
    from PySide6.QtCore import QObject, Signal
    from PySide6.QtWidgets import QApplication
    PYSIDE_AVAILABLE = True
except ImportError:
    PYSIDE_AVAILABLE = False
    class QObject:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

    def Signal(*args: Any) -> Any:
        class _MockSignal:
            def connect(self, slot: Any) -> None:
                pass
            def emit(self, *emit_args: Any) -> None:
                pass
        return _MockSignal()

    class QApplication:
        @classmethod
        def instance(cls) -> None:
            return None


class ThemeMode(Enum):
    """Available theme modes."""
    LIGHT = "light"
    DARK = "dark"


# Centralized design token mappings for code-level access (e.g. charts)
LIGHT_TOKENS: Dict[str, str] = {
    "canvas": "#F8FAFC",
    "surface": "#FFFFFF",
    "surface_subtle": "#F1F5F9",
    "text_primary": "#0F172A",
    "text_secondary": "#475569",
    "border": "#E2E8F0",
    "accent": "#4F46E5",
    "accent_hover": "#4338CA",
    "focus": "#0EA5E9",
    "success": "#10B981",
    "warning": "#F59E0B",
    "error": "#EF4444",
}

DARK_TOKENS: Dict[str, str] = {
    "canvas": "#0F172A",
    "surface": "#1E293B",
    "surface_subtle": "#111827",
    "text_primary": "#F8FAFC",
    "text_secondary": "#94A3B8",
    "border": "#334155",
    "accent": "#6366F1",
    "accent_hover": "#4F46E5",
    "focus": "#38BDF8",
    "success": "#34D399",
    "warning": "#FBBF24",
    "error": "#F87171",
}


class ThemeManager(QObject):
    """Manages application-wide theme state and stylesheet application."""

    theme_changed = Signal(ThemeMode)

    _instance: Optional["ThemeManager"] = None

    def __init__(self, initial_mode: ThemeMode = ThemeMode.LIGHT) -> None:
        super().__init__()
        self._current_mode = initial_mode
        self._themes_dir = Path(__file__).parent

    @classmethod
    def get_instance(cls) -> "ThemeManager":
        """Singleton accessor for ThemeManager."""
        if cls._instance is None:
            cls._instance = ThemeManager()
        return cls._instance

    @property
    def current_mode(self) -> ThemeMode:
        """Return the current active ThemeMode."""
        return self._current_mode

    @property
    def is_dark(self) -> bool:
        """Return True if currently in Dark mode."""
        return self._current_mode == ThemeMode.DARK

    @property
    def tokens(self) -> Dict[str, str]:
        """Return the dictionary of color tokens for the current theme."""
        return DARK_TOKENS if self.is_dark else LIGHT_TOKENS

    def get_stylesheet(self, mode: Optional[ThemeMode] = None) -> str:
        """Read and return the QSS stylesheet for the given mode (defaults to current)."""
        target_mode = mode or self._current_mode
        qss_file = self._themes_dir / f"{target_mode.value}.qss"
        if not qss_file.exists():
            raise FileNotFoundError(f"Stylesheet not found at {qss_file}")
        return qss_file.read_text(encoding="utf-8")

    def apply_theme(self, app: Optional[QApplication] = None, mode: Optional[ThemeMode] = None) -> None:
        """Apply the theme's stylesheet to the application instance."""
        target_mode = mode or self._current_mode
        self._current_mode = target_mode
        stylesheet = self.get_stylesheet(target_mode)

        target_app = app or QApplication.instance()
        if target_app is not None:
            target_app.setStyleSheet(stylesheet)

        self.theme_changed.emit(self._current_mode)

    def toggle_theme(self, app: Optional[QApplication] = None) -> ThemeMode:
        """Toggle between Light and Dark themes, apply to app, and return new mode."""
        new_mode = ThemeMode.LIGHT if self._current_mode == ThemeMode.DARK else ThemeMode.DARK
        self.apply_theme(app=app, mode=new_mode)
        return new_mode
