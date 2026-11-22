"""Command-Line Shell page for PRIME OS."""

from typing import Optional

from ui.qt_compat import (
    Qt, QWidget, QVBoxLayout, QHBoxLayout, QScrollArea, QFrame,
    QLabel, QLineEdit, QPushButton, QTextEdit, QFont, QColor,
    QSizePolicy,
)
from ui.components.stat_card import StatCard
from core.shell.shell import Shell
from core.shell.models import ShellContext


_PRIMARY = "#4F46E5"
_SUCCESS = "#10B981"
_ERROR   = "#EF4444"
_WARNING = "#F59E0B"
_SURFACE = "#1E293B"
_TEXT    = "#F8FAFC"


class ShellPage(QWidget):
    """Interactive terminal emulator page for PRIME OS Command-Line Shell."""

    def __init__(self, context: ShellContext, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.shell = Shell(context)
        self._cmd_count: int = 0
        self._last_exit_code: int = 0
        self._setup_ui()
        self._print_banner()

    # ------------------------------------------------------------------ #
    #  UI Construction                                                      #
    # ------------------------------------------------------------------ #

    def _setup_ui(self) -> None:
        """Build scrollable page layout."""
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setFrameShape(QFrame.NoFrame)

        content = QWidget()
        content.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        scroll.setWidget(content)
        outer.addWidget(scroll)

        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        # Section 1 — Stat Cards
        layout.addWidget(self._build_stat_cards())

        # Section 2 — Terminal
        layout.addWidget(self._build_terminal_card())

        # Section 3 — Help reference
        layout.addWidget(self._build_reference_card())

        layout.addStretch()

    def _card_frame(self) -> QFrame:
        """Create a styled card frame."""
        frame = QFrame()
        frame.setObjectName("card_frame")
        frame.setStyleSheet(
            "QFrame#card_frame {"
            "  background: #1E293B;"
            "  border: 1px solid #334155;"
            "  border-radius: 8px;"
            "}"
        )
        return frame

    def _build_stat_cards(self) -> QWidget:
        container = QWidget()
        row = QHBoxLayout(container)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(16)

        self._stat_user   = StatCard("Session User",   "student1")
        self._stat_cmds   = StatCard("Commands Run",   "0")
        self._stat_exit   = StatCard("Last Exit Code", "0")
        self._stat_cwd    = StatCard("Working Dir",    "/")

        for card in (self._stat_user, self._stat_cmds, self._stat_exit, self._stat_cwd):
            row.addWidget(card)

        return container

    def _build_terminal_card(self) -> QFrame:
        card = self._card_frame()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Title
        title = QLabel("🖥  Terminal")
        title.setStyleSheet("color: #F8FAFC; font-size: 14px; font-weight: bold;")
        layout.addWidget(title)

        # Terminal output
        self.terminal_output = QTextEdit()
        self.terminal_output.setReadOnly(True)
        self.terminal_output.setMinimumHeight(400)
        self.terminal_output.setFont(QFont("Courier New", 10))
        self.terminal_output.setStyleSheet(
            "QTextEdit {"
            "  background-color: #0F172A;"
            "  color: #E2E8F0;"
            "  border: 1px solid #334155;"
            "  border-radius: 4px;"
            "  padding: 8px;"
            "  selection-background-color: #4F46E5;"
            "}"
        )
        layout.addWidget(self.terminal_output)

        # Input row
        input_row = QHBoxLayout()
        input_row.setSpacing(8)

        self._prompt_label = QLabel(self._prompt_text())
        self._prompt_label.setFont(QFont("Courier New", 10))
        self._prompt_label.setStyleSheet("color: #10B981; font-weight: bold;")
        input_row.addWidget(self._prompt_label)

        self.cmd_input = QLineEdit()
        self.cmd_input.setFont(QFont("Courier New", 10))
        self.cmd_input.setPlaceholderText("Enter command…")
        self.cmd_input.setStyleSheet(
            "QLineEdit {"
            "  background-color: #1E293B;"
            "  color: #F8FAFC;"
            "  border: 1px solid #4F46E5;"
            "  border-radius: 4px;"
            "  padding: 6px 8px;"
            "}"
            "QLineEdit:focus { border-color: #818CF8; }"
        )
        self.cmd_input.returnPressed.connect(self._on_execute)
        input_row.addWidget(self.cmd_input, stretch=1)

        exec_btn = QPushButton("Execute")
        exec_btn.setFixedWidth(90)
        exec_btn.setStyleSheet(
            "QPushButton {"
            "  background: #4F46E5; color: white; border: none;"
            "  border-radius: 4px; padding: 6px 12px; font-weight: bold;"
            "}"
            "QPushButton:hover { background: #6366F1; }"
            "QPushButton:pressed { background: #4338CA; }"
        )
        exec_btn.clicked.connect(self._on_execute)
        input_row.addWidget(exec_btn)

        clear_btn = QPushButton("Clear")
        clear_btn.setFixedWidth(70)
        clear_btn.setStyleSheet(
            "QPushButton {"
            "  background: #334155; color: #CBD5E1; border: none;"
            "  border-radius: 4px; padding: 6px 12px;"
            "}"
            "QPushButton:hover { background: #475569; }"
        )
        clear_btn.clicked.connect(self._on_clear)
        input_row.addWidget(clear_btn)

        layout.addLayout(input_row)
        return card

    def _build_reference_card(self) -> QFrame:
        """Quick-reference command table card."""
        card = self._card_frame()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        title = QLabel("📋  Quick Reference")
        title.setStyleSheet("color: #F8FAFC; font-size: 14px; font-weight: bold;")
        layout.addWidget(title)

        ref_text = (
            "General:   help [cmd]  |  clear  |  history  |  exit\n"
            "Process:   ps  |  run --name &lt;n&gt; --burst &lt;b&gt; [--arrival &lt;a&gt;] [--priority &lt;p&gt;]  |  kill &lt;pid&gt;\n"
            "Filesystem: pwd  |  ls [path]  |  cd &lt;path&gt;  |  mkdir &lt;path&gt;  |  touch &lt;path&gt;  "
            "|  cat &lt;path&gt;  |  write &lt;path&gt; &lt;text&gt;  |  rm [-r] &lt;path&gt;\n"
            "Subsystems: whoami  |  security  |  memory  |  disk [algo]  |  deadlock"
        )
        ref_label = QLabel(ref_text)
        ref_label.setFont(QFont("Courier New", 9))
        ref_label.setStyleSheet("color: #94A3B8;")
        ref_label.setWordWrap(True)
        layout.addWidget(ref_label)

        return card

    # ------------------------------------------------------------------ #
    #  Terminal Logic                                                       #
    # ------------------------------------------------------------------ #

    def _prompt_text(self) -> str:
        return self.shell.prompt

    def _print_banner(self) -> None:
        banner = (
            "╔══════════════════════════════════════════════════════╗\n"
            "║         PRIME OS — Command-Line Shell v1.0           ║\n"
            "║  Type 'help' for available commands.                  ║\n"
            "╚══════════════════════════════════════════════════════╝\n"
        )
        self._append_terminal(banner, color="#6366F1")

    def _append_terminal(self, text: str, color: str = "#E2E8F0") -> None:
        """Append coloured text to the terminal output."""
        escaped = (
            text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace("\n", "<br>")
                .replace(" ", "&nbsp;")
        )
        html = f'<span style="color:{color}; font-family: Courier New, monospace;">{escaped}</span>'
        self.terminal_output.append(html)
        # Scroll to bottom
        sb = self.terminal_output.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _on_execute(self) -> None:
        """Read input, execute command, display result."""
        raw = self.cmd_input.text().strip()
        self.cmd_input.clear()

        # Print prompt + command
        prompt = self._prompt_text()
        self._append_terminal(f"{prompt}{raw}", color="#10B981")

        if not raw:
            self._prompt_label.setText(self._prompt_text())
            return

        self._cmd_count += 1
        result = self.shell.execute(raw)

        if result.clear_requested:
            self._on_clear()
            self._last_exit_code = 0
        elif result.exit_requested:
            self._append_terminal(result.output, color="#F59E0B")
            self.terminal_output.append("")
            self._last_exit_code = 0
            self._print_banner()
        else:
            if result.output:
                col = "#E2E8F0" if result.success else "#FCA5A5"
                self._append_terminal(result.output, color=col)
            if result.error:
                self._append_terminal(f"Error: {result.error}", color=_ERROR)
            self._last_exit_code = 0 if result.success else 1

        self._prompt_label.setText(self._prompt_text())
        self._update_stat_cards()

    def _on_clear(self) -> None:
        """Clear terminal output and re-print banner."""
        self.terminal_output.clear()
        self._print_banner()

    def _update_stat_cards(self) -> None:
        """Refresh all stat cards with latest context values."""
        user = self.shell.context.security_manager.current_username
        cwd  = self.shell.context.file_system.pwd()

        self._stat_user.set_value(user)
        self._stat_cmds.set_value(str(self._cmd_count))
        self._stat_exit.set_value(str(self._last_exit_code))
        self._stat_cwd.set_value(cwd)

    def refresh(self) -> None:
        """Called by navigation system when page becomes active."""
        self._update_stat_cards()
        self._prompt_label.setText(self._prompt_text())
