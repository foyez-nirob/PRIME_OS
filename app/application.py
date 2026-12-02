"""Application factory and lifecycle setup for PRIME OS."""

import sys
from typing import Optional
from app.paths import get_resource_path
from ui.qt_compat import QApplication, PYSIDE_AVAILABLE
from ui.main_window import MainWindow
from ui.themes.theme_manager import ThemeManager, ThemeMode, load_bundled_fonts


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

    # Register bundled OFL typography (IBM Plex Sans, JetBrains Mono)
    load_bundled_fonts()

    # Set application window icon if available
    try:
        from PySide6.QtGui import QIcon
        icon_path = get_resource_path("resources/icons/icon.png")
        if icon_path.exists():
            app.setWindowIcon(QIcon(str(icon_path)))
    except Exception:
        pass

    # Initialize theme manager and apply Warm Mineral light theme by default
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
