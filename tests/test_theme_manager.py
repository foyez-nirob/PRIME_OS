"""Unit tests for PRIME OS ThemeManager, QSS stylesheets, and design tokens."""

import unittest
from pathlib import Path
from ui.themes.theme_manager import (
    ThemeMode, LIGHT_TOKENS, DARK_TOKENS, ThemeManager
)


class TestThemeManagerAndTokens(unittest.TestCase):
    """Test case for theme tokens and stylesheet integrity."""

    def test_theme_mode_enum(self) -> None:
        """Verify ThemeMode enum values."""
        self.assertEqual(ThemeMode.LIGHT.value, "light")
        self.assertEqual(ThemeMode.DARK.value, "dark")

    def test_light_palette_tokens_exact_values(self) -> None:
        """Verify all 12 approved light-theme color tokens match the specification exactly."""
        expected_light = {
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
        for token_name, expected_hex in expected_light.items():
            self.assertIn(token_name, LIGHT_TOKENS, f"Missing token {token_name} in LIGHT_TOKENS")
            self.assertEqual(
                LIGHT_TOKENS[token_name],
                expected_hex,
                f"Mismatch for token {token_name}: expected {expected_hex}, got {LIGHT_TOKENS[token_name]}"
            )

    def test_dark_palette_tokens_completeness(self) -> None:
        """Verify dark theme palette contains all corresponding tokens."""
        for token_name in LIGHT_TOKENS.keys():
            self.assertIn(token_name, DARK_TOKENS, f"Token {token_name} missing from DARK_TOKENS")
        # Verify accent preserves indigo identity
        self.assertEqual(DARK_TOKENS["accent"], "#6366F1")
        self.assertEqual(DARK_TOKENS["accent_hover"], "#4F46E5")

    def test_stylesheet_files_exist_and_not_empty(self) -> None:
        """Verify that light.qss and dark.qss exist and contain valid stylesheet selectors."""
        themes_dir = Path(__file__).parent.parent / "ui" / "themes"
        light_file = themes_dir / "light.qss"
        dark_file = themes_dir / "dark.qss"

        self.assertTrue(light_file.exists(), "light.qss does not exist")
        self.assertTrue(dark_file.exists(), "dark.qss does not exist")

        light_css = light_file.read_text(encoding="utf-8")
        dark_css = dark_file.read_text(encoding="utf-8")

        self.assertGreater(len(light_css), 100, "light.qss is unexpectedly empty or short")
        self.assertGreater(len(dark_css), 100, "dark.qss is unexpectedly empty or short")

        # Verify key selectors and tokens
        self.assertIn("#F8FAFC", light_css)
        self.assertIn("#4F46E5", light_css)
        self.assertIn("#0F172A", dark_css)
        self.assertIn("#6366F1", dark_css)
        self.assertIn("sidebar_frame", light_css)
        self.assertIn("sidebar_frame", dark_css)

    def test_theme_manager_stylesheet_retrieval(self) -> None:
        """Verify ThemeManager reads stylesheets correctly."""
        # Non-GUI testing of get_stylesheet
        manager = ThemeManager(initial_mode=ThemeMode.LIGHT)
        light_sheet = manager.get_stylesheet(ThemeMode.LIGHT)
        dark_sheet = manager.get_stylesheet(ThemeMode.DARK)

        self.assertIn("#F8FAFC", light_sheet)
        self.assertIn("#0F172A", dark_sheet)


if __name__ == "__main__":
    unittest.main()
