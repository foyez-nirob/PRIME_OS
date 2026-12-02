"""Theme manager for PRIME OS.

Handles light/dark theme switching, QSS stylesheet loading,
centralized Technical Editorial Minimalism design tokens, and bundled font loading.
"""

import sys
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any

try:
    from PySide6.QtCore import QObject, Signal
    from PySide6.QtGui import QFont, QFontDatabase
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

    class QFont:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

    class QFontDatabase:
        @classmethod
        def addApplicationFont(cls, path: str) -> int:
            return -1

    class QApplication:
        @classmethod
        def instance(cls) -> None:
            return None

class ThemeMode(Enum):
    """Available theme modes."""
    LIGHT = "light"
    DARK = "dark"


UI_FONT_FAMILY = "IBM Plex Sans"
MONO_FONT_FAMILY = "JetBrains Mono"
UI_FONT_FALLBACKS = ["IBM Plex Sans", "Avenir Next", "Helvetica Neue"]
MONO_FONT_FALLBACKS = ["JetBrains Mono", "Menlo", "Monaco", "Courier New"]


# Warm Mineral (Light) & Midnight Slate (Dark) with Deep Mineral Jade accent
LIGHT_TOKENS: Dict[str, str] = {
    "canvas": "#F6F5F1",
    "surface": "#FCFCFA",
    "surface_elevated": "#FFFFFF",
    "surface_subtle": "#EEECE6",
    "sidebar": "#EBE9E2",
    "text_primary": "#181A1B",
    "text_secondary": "#555956",
    "text_muted": "#848883",
    "border": "#DFDDD4",
    "border_strong": "#C8C5BA",
    "accent": "#1B6B63",
    "accent_hover": "#14544D",
    "accent_subtle": "#E4F0EE",
    "focus": "#2A8C82",
    "success": "#237A57",
    "warning": "#B57214",
    "error": "#B83B3B",
}

DARK_TOKENS: Dict[str, str] = {
    "canvas": "#111417",
    "surface": "#181C20",
    "surface_elevated": "#1F2429",
    "surface_subtle": "#15181C",
    "sidebar": "#13161A",
    "text_primary": "#ECEFEA",
    "text_secondary": "#9CA49F",
    "text_muted": "#6A736E",
    "border": "#272D33",
    "border_strong": "#363E46",
    "accent": "#34A89A",
    "accent_hover": "#46BEB0",
    "accent_subtle": "#182E2B",
    "focus": "#4CC2B4",
    "success": "#3FB984",
    "warning": "#E09F3E",
    "error": "#E06464",
}

# Restrained architectural mineral palette for data visualizations
CHART_PALETTE: List[str] = [
    "#1B6B63",  # Mineral Jade
    "#3B6E8C",  # Steel Blue
    "#B57214",  # Warm Ochre
    "#5E6B82",  # Graphite Blue
    "#7D6145",  # Bronze Umber
    "#2E7D6F",  # Sea Slate
    "#8C5362",  # Muted Plum
    "#4B7A47",  # Moss
]


def _resolve_resource_root() -> Path:
    """Resolve base project or PyInstaller bundle directory without importing app layer."""
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent.parent


def load_bundled_fonts() -> List[str]:
    """Register bundled OFL fonts (IBM Plex Sans, JetBrains Mono) with Qt.

    Must be invoked after QApplication exists; degrades cleanly if fonts are absent.
    """
    if not PYSIDE_AVAILABLE or QApplication.instance() is None:
        return []

    fonts_dir = _resolve_resource_root() / "resources" / "fonts"
    if not fonts_dir.exists():
        return []

    loaded: List[str] = []
    for ttf_path in sorted(fonts_dir.glob("*.ttf")):
        font_id = QFontDatabase.addApplicationFont(str(ttf_path))
        if font_id >= 0:
            loaded.extend(QFontDatabase.applicationFontFamilies(font_id))
    return sorted(set(loaded))


def get_ui_font(point_size: int = 12, bold: bool = False, semibold: bool = False) -> QFont:
    """Return a QFont configured for UI text with macOS editorial fallbacks."""
    font = QFont(UI_FONT_FAMILY, point_size)
    if PYSIDE_AVAILABLE and hasattr(font, "setFamilies"):
        font.setFamilies(UI_FONT_FALLBACKS)
    if bold and hasattr(font, "setBold"):
        font.setBold(True)
    elif semibold and PYSIDE_AVAILABLE and hasattr(QFont, "Weight"):
        font.setWeight(QFont.Weight.DemiBold)
    return font


def get_mono_font(point_size: int = 11, bold: bool = False, semibold: bool = False) -> QFont:
    """Return a QFont configured for tabular numeric / terminal output."""
    font = QFont(MONO_FONT_FAMILY, point_size)
    if PYSIDE_AVAILABLE and hasattr(font, "setFamilies"):
        font.setFamilies(MONO_FONT_FALLBACKS)
    if bold and hasattr(font, "setBold"):
        font.setBold(True)
    elif semibold and PYSIDE_AVAILABLE and hasattr(QFont, "Weight"):
        font.setWeight(QFont.Weight.DemiBold)
    return font


class ThemeManager(QObject):
    """Manages application-wide theme state and stylesheet application."""

    theme_changed = Signal(ThemeMode)

    _instance: Optional["ThemeManager"] = None

    def __init__(self, initial_mode: ThemeMode = ThemeMode.LIGHT) -> None:
        super().__init__()
        self._current_mode = initial_mode
        bundled_themes = _resolve_resource_root() / "ui" / "themes"
        self._themes_dir = bundled_themes if bundled_themes.exists() else Path(__file__).parent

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
