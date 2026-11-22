"""Application factory and lifecycle setup for PRIME OS."""

import sys
from typing import Optional
from ui.qt_compat import QApplication, PYSIDE_AVAILABLE
from ui.main_window import MainWindow
from ui.themes.theme_manager import ThemeManager, ThemeMode


def create_application(argv: Optional[list] = None) -> Optional[QApplication]:
    """Create and configure the QApplication instance."""
    if not PYSIDE_AVAILABLE:
        print(
            "\n[PRIME OS Warning] PySide6 is not yet installed in the current Python environment.\n"
            "Please ensure dependencies are installed via:\n"
            "    pip install -r requirements.txt\n"
        )
        return None

    app = QApplication.instance()
    if app is None:
        app = QApplication(argv or sys.argv)

    app.setApplicationName("PRIME OS")
    app.setApplicationDisplayName("PRIME OS — Interactive Operating System Simulator")
    app.setOrganizationName("PRIME")

    # Initialize theme manager and apply default light theme
    theme_mgr = ThemeManager.get_instance()
    theme_mgr.apply_theme(app=app, mode=ThemeMode.LIGHT)

    return app


def launch_app() -> int:
    """Initialize application, instantiate main window, and start Qt event loop."""
    app = create_application()
    if app is None:
        return 1

    window = MainWindow()
    window.show()
    return app.exec()
