"""Unit tests for application metadata, module registrations, and navigation integrity."""

import unittest
from ui.main_window import MainWindow
from ui.components.sidebar import Sidebar
from ui.pages.dashboard_page import DashboardPage


class TestApplicationFoundation(unittest.TestCase):
    """Test suite verifying structure, page registrations, and navigation metadata."""

    def test_all_ten_modules_registered_in_page_metadata(self) -> None:
        """Verify that exactly all ten required modules are registered in MainWindow.PAGE_METADATA."""
        expected_modules = [
            "dashboard",
            "process",
            "cpu",
            "memory",
            "virtual_memory",
            "deadlock",
            "file_system",
            "disk",
            "security",
            "shell",
        ]
        registered_keys = list(MainWindow.PAGE_METADATA.keys())
        self.assertEqual(len(registered_keys), 10, "MainWindow must define exactly 10 modules")

        for mod_id in expected_modules:
            self.assertIn(mod_id, MainWindow.PAGE_METADATA, f"Module '{mod_id}' missing from PAGE_METADATA")
            meta = MainWindow.PAGE_METADATA[mod_id]
            self.assertTrue(len(meta["title"]) > 0, f"Module '{mod_id}' missing title")
            self.assertTrue(len(meta["desc"]) > 0, f"Module '{mod_id}' missing description")

    def test_sidebar_nav_items_match_ten_modules(self) -> None:
        """Verify that the sidebar defines exactly 10 navigation items matching PAGE_METADATA."""
        sidebar_items = Sidebar.MODULE_ITEMS
        self.assertEqual(len(sidebar_items), 10, "Sidebar must have exactly 10 navigation items")

        for item_id, label, icon in sidebar_items:
            self.assertIn(item_id, MainWindow.PAGE_METADATA, f"Sidebar item '{item_id}' not in PAGE_METADATA")
            self.assertTrue(len(label) > 0, f"Sidebar item '{item_id}' has empty label")
            self.assertTrue(len(icon) > 0, f"Sidebar item '{item_id}' has empty icon")

    def test_dashboard_pending_modules_definitions(self) -> None:
        """Verify that DashboardPage defines overview cards for the 9 pending modules."""
        definitions = DashboardPage.MODULE_DEFINITIONS
        self.assertEqual(len(definitions), 9, "Dashboard must list the 9 pending OS algorithm modules")

        for mod_id, title, icon, desc in definitions:
            self.assertIn(mod_id, MainWindow.PAGE_METADATA, f"Dashboard module '{mod_id}' not in PAGE_METADATA")
            self.assertTrue(len(desc) > 0)


if __name__ == "__main__":
    unittest.main()
