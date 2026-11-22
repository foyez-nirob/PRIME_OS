import os
import sys

# Ensure offscreen Qt platform
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QWheelEvent

from ui.main_window import MainWindow
from ui.themes.theme_manager import ThemeManager, ThemeMode
from ui.components.smooth_table import SmoothTableWidget

def test_page_scrolling(page_id: str, win_width: int, win_height: int, theme: ThemeMode):
    app = QApplication.instance() or QApplication(sys.argv)
    theme_mgr = ThemeManager()
    theme_mgr.apply_theme(app=app, mode=theme)
    
    window = MainWindow()
    window.resize(win_width, win_height)
    window.show()
    app.processEvents()

    # Navigate to page
    window.navigate_to_page(page_id)
    app.processEvents()

    page = window.stacked_widget.currentWidget()
    scroll = page.scroll_area
    content = scroll.widget()

    # If Virtual Memory page, run the sample workload to populate table
    if page_id == "virtual_memory":
        page._load_default_workload()
        app.processEvents()
    elif page_id == "memory":
        page._on_load_demonstration()
        app.processEvents()

    app.processEvents()
    content.layout().activate()
    app.processEvents()

    vsb = scroll.verticalScrollBar()
    hsb = scroll.horizontalScrollBar()
    viewport = scroll.viewport()

    # Check horizontal scrollbar
    hsb_needed = hsb.maximum() > 0 or hsb.isVisible()
    
    # Scroll to bottom
    vsb.setValue(vsb.maximum())
    app.processEvents()

    viewport_height = viewport.height()
    viewport_bottom_in_content = vsb.value() + viewport_height
    content_height = content.height()

    # Find bottom-most child widget in content
    children = [child for child in content.findChildren(object) if hasattr(child, 'geometry') and child != content and child.parent() == content]
    max_child_bottom = 0
    bottom_child_name = ""
    for child in children:
        b = child.geometry().bottom()
        if b > max_child_bottom:
            max_child_bottom = b
            bottom_child_name = child.__class__.__name__

    # Verify bottom reachability
    is_bottom_visible = viewport_bottom_in_content >= max_child_bottom

    print(f"[{theme.value.upper()} | {win_width}x{win_height} | {page_id}]")
    print(f"  Viewport: {viewport.width()}x{viewport.height()} | Content: {content.width()}x{content_height}")
    print(f"  VSB max: {vsb.maximum()} | VSB val: {vsb.value()} | Viewport Bottom in Content: {viewport_bottom_in_content}")
    print(f"  Max child bottom ({bottom_child_name}): {max_child_bottom}")
    print(f"  HSB needed: {hsb_needed} (max={hsb.maximum()})")
    print(f"  Is bottom visible?: {is_bottom_visible}")

    assert not hsb_needed, f"Horizontal scrollbar appeared for {page_id} at {win_width}x{win_height}"
    assert is_bottom_visible, f"Bottom content clipped for {page_id} at {win_width}x{win_height}: child_bottom={max_child_bottom} > viewport_bottom={viewport_bottom_in_content}"

    # Test SmoothTableWidget wheel forwarding
    tables = content.findChildren(SmoothTableWidget)
    for table in tables:
        # Simulate wheel down event
        wheel_event = QWheelEvent(
            QPoint(10, 10),
            QPoint(10, 10),
            QPoint(0, 0),
            QPoint(0, -120),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False
        )
        table.wheelEvent(wheel_event)

    window.close()
    return True

if __name__ == "__main__":
    sizes = [(960, 640), (1200, 800), (1600, 1000)]
    themes = [ThemeMode.LIGHT, ThemeMode.DARK]
    pages = ["memory", "virtual_memory"]

    success = True
    for theme in themes:
        for size in sizes:
            for page in pages:
                try:
                    test_page_scrolling(page, size[0], size[1], theme)
                except Exception as e:
                    print(f"FAILED: {e}")
                    import traceback
                    traceback.print_exc()
                    success = False

    if success:
        print("\n>>> ALL SCROLLING & RESPONSIVENESS VERIFICATIONS PASSED SUCCESSFULLY! <<<")
    else:
        sys.exit(1)
