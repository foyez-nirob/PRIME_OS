"""Unit tests for PRIME OS ThemeManager, QSS stylesheets, design tokens, and bundled fonts."""

import os
import unittest
from pathlib import Path
from ui.themes.theme_manager import (
    ThemeMode, LIGHT_TOKENS, DARK_TOKENS, CHART_PALETTE, ThemeManager, load_bundled_fonts
)


class TestThemeManagerAndTokens(unittest.TestCase):
    """Test case for Warm Mineral / Midnight Slate theme tokens and stylesheet integrity."""

    def test_theme_mode_enum(self) -> None:
        """Verify ThemeMode enum values."""
        self.assertEqual(ThemeMode.LIGHT.value, "light")
        self.assertEqual(ThemeMode.DARK.value, "dark")

    def test_light_palette_tokens_exact_values(self) -> None:
        """Verify all Warm Mineral light-theme color tokens match specification."""
        expected_light = {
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
        for token_name, expected_hex in expected_light.items():
            self.assertIn(token_name, LIGHT_TOKENS, f"Missing token {token_name} in LIGHT_TOKENS")
            self.assertEqual(
                LIGHT_TOKENS[token_name],
                expected_hex,
                f"Mismatch for token {token_name}: expected {expected_hex}, got {LIGHT_TOKENS[token_name]}"
            )

    def test_dark_palette_tokens_completeness(self) -> None:
        """Verify Midnight Slate dark theme palette contains all corresponding tokens."""
        for token_name in LIGHT_TOKENS.keys():
            self.assertIn(token_name, DARK_TOKENS, f"Token {token_name} missing from DARK_TOKENS")
        self.assertEqual(DARK_TOKENS["canvas"], "#111417")
        self.assertEqual(DARK_TOKENS["accent"], "#34A89A")
        self.assertEqual(DARK_TOKENS["accent_hover"], "#46BEB0")

    def test_chart_palette_non_empty(self) -> None:
        """Verify architectural mineral chart palette is configured."""
        self.assertGreaterEqual(len(CHART_PALETTE), 6)
        self.assertEqual(CHART_PALETTE[0], "#1B6B63")

    def test_stylesheet_files_exist_and_not_empty(self) -> None:
        """Verify that light.qss and dark.qss exist and contain valid stylesheet selectors."""
        themes_dir = Path(__file__).parent.parent / "ui" / "themes"
        light_file = themes_dir / "light.qss"
        dark_file = themes_dir / "dark.qss"

        self.assertTrue(light_file.exists(), "light.qss does not exist")
        self.assertTrue(dark_file.exists(), "dark.qss does not exist")

        light_css = light_file.read_text(encoding="utf-8")
        dark_css = dark_file.read_text(encoding="utf-8")

        self.assertGreater(len(light_css), 200)
        self.assertGreater(len(dark_css), 200)

        self.assertIn("#F6F5F1", light_css)
        self.assertIn("#1B6B63", light_css)
        self.assertIn("#111417", dark_css)
        self.assertIn("#34A89A", dark_css)
        self.assertIn("IBM Plex Sans", light_css)
        self.assertIn("JetBrains Mono", light_css)
        self.assertIn("sidebar_frame", light_css)
        self.assertIn("sidebar_frame", dark_css)

    def test_theme_manager_stylesheet_retrieval(self) -> None:
        """Verify ThemeManager reads stylesheets correctly."""
        manager = ThemeManager(initial_mode=ThemeMode.LIGHT)
        light_sheet = manager.get_stylesheet(ThemeMode.LIGHT)
        dark_sheet = manager.get_stylesheet(ThemeMode.DARK)

        self.assertIn("#F6F5F1", light_sheet)
        self.assertIn("#111417", dark_sheet)

    def test_bundled_fonts_register_in_qt(self) -> None:
        """Verify bundled IBM Plex Sans and JetBrains Mono TTF files load when Qt is active."""
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from ui.qt_compat import QApplication, PYSIDE_AVAILABLE
        if PYSIDE_AVAILABLE:
            app = QApplication.instance() or QApplication([])
            families = load_bundled_fonts()
            self.assertIn("IBM Plex Sans", families)
            self.assertIn("JetBrains Mono", families)


if __name__ == "__main__":
    unittest.main()
