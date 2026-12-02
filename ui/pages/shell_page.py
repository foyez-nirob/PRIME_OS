"""Command-Line Shell page for PRIME OS."""

from typing import List, Optional, Tuple

from ui.qt_compat import (
    Qt, QEvent, QObject, QWidget, QVBoxLayout, QHBoxLayout, QScrollArea,
    QFrame, QLabel, QLineEdit, QPushButton, QTextEdit, QSplitter,
    QSizePolicy, QSize,
)
from ui.components.stat_card import StatCard
from ui.components.telemetry_strip import TelemetryStrip
from ui.components.icons import render_icon
from ui.themes.theme_manager import ThemeManager, get_mono_font
from core.shell.shell import Shell
from core.shell.models import ShellContext


class ShellPage(QWidget):
    """Interactive terminal emulator page (Integrated Console Workbench)."""

    QUICK_COMMANDS: List[Tuple[str, List[Tuple[str, str]]]] = [
        ("General", [
            ("help", "help"),
            ("history", "history"),
            ("clear", "clear"),
        ]),
        ("Process", [
            ("ps", "ps"),
            ("run --name task --burst 5", "run --name task --burst 5"),
        ]),
        ("Filesystem", [
            ("pwd", "pwd"),
            ("ls", "ls"),
            ("cat /home/user/welcome.txt", "cat /home/user/welcome.txt"),
        ]),
        ("Subsystems", [
            ("whoami", "whoami"),
            ("memory", "memory"),
            ("disk LOOK", "disk LOOK"),
            ("deadlock", "deadlock"),
            ("security", "security"),
        ]),
    ]

    def __init__(self, context: ShellContext, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.shell = Shell(context)
        self._cmd_count: int = 0
        self._last_exit_code: int = 0
        self._history_cursor: int = 0
        self._draft_input: str = ""
        self._entries: List[Tuple[str, str]] = []  # (kind, text)
        self._theme_mgr = ThemeManager.get_instance()

        self._setup_ui()
        self._theme_mgr.theme_changed.connect(self._on_theme_changed)
        self._print_banner()

    def _on_theme_changed(self, *_args: object) -> None:
        self._sync_theme_icons()
        self._rerender_entries()

    def _setup_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setFrameShape(QFrame.Shape.NoFrame if hasattr(QFrame, "Shape") else 0)

        content = QWidget()
        content.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        scroll.setWidget(content)
        outer.addWidget(scroll)

        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 18, 20, 20)
        layout.setSpacing(14)

        layout.addWidget(self._build_stat_cards())

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(self._build_terminal_card())
        splitter.addWidget(self._build_reference_card())
        splitter.setStretchFactor(0, 72)
        splitter.setStretchFactor(1, 28)

        layout.addWidget(splitter, stretch=1)
        self._sync_theme_icons()

    def _build_stat_cards(self) -> QWidget:
        self._stat_user = StatCard("Session User", "student1", "Active UID")
        self._stat_cmds = StatCard("Commands Run", "0", "Dispatched")
        self._stat_exit = StatCard("Exit Code", "0", "Last status")
        self._stat_cwd = StatCard("Working Dir", "/", "VFS CWD")

        return TelemetryStrip([
            self._stat_user,
            self._stat_cmds,
            self._stat_exit,
            self._stat_cwd,
        ])

    def _build_terminal_card(self) -> QFrame:
        card = QFrame()
        card.setProperty("class", "content_card")
        card.setMinimumWidth(420)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        top_row = QHBoxLayout()
        title = QLabel("Interactive Console")
        title.setProperty("class", "section_title")
        top_row.addWidget(title)
        top_row.addStretch()

        hint = QLabel("User-space simulated kernel CLI")
        hint.setProperty("class", "muted_text")
        top_row.addWidget(hint)
        layout.addLayout(top_row)

        self.terminal_output = QTextEdit()
        self.terminal_output.setObjectName("terminal_output")
        self.terminal_output.setReadOnly(True)
        self.terminal_output.setMinimumHeight(380)
        self.terminal_output.setFont(get_mono_font(12))
        self.terminal_output.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(self.terminal_output, stretch=1)

        input_row = QHBoxLayout()
        input_row.setSpacing(8)

        self._prompt_label = QLabel(self._prompt_text())
        self._prompt_label.setFont(get_mono_font(11, bold=True))
        self._prompt_label.setProperty("class", "mono_label")
        input_row.addWidget(self._prompt_label)

        self.cmd_input = QLineEdit()
        self.cmd_input.setObjectName("terminal_input")
        self.cmd_input.setFont(get_mono_font(12))
        self.cmd_input.setPlaceholderText("Enter command (type 'help' or press Up/Down for history)...")
        self.cmd_input.returnPressed.connect(self._on_execute)
        if hasattr(self.cmd_input, "installEventFilter"):
            self.cmd_input.installEventFilter(self)
        input_row.addWidget(self.cmd_input, stretch=1)

        self.exec_btn = QPushButton("Execute")
        self.exec_btn.setProperty("class", "btn_primary")
        self.exec_btn.setIconSize(QSize(14, 14))
        self.exec_btn.clicked.connect(self._on_execute)
        input_row.addWidget(self.exec_btn)

        clear_btn = QPushButton("Clear")
        clear_btn.setProperty("class", "btn_secondary")
        clear_btn.clicked.connect(self._on_clear)
        input_row.addWidget(clear_btn)

        layout.addLayout(input_row)
        return card

    def _build_reference_card(self) -> QFrame:
        card = QFrame()
        card.setProperty("class", "content_card")
        card.setMinimumWidth(210)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        title = QLabel("Quick Reference")
        title.setProperty("class", "section_title")
        layout.addWidget(title)

        sub = QLabel("Click a template below to insert it into the console.")
        sub.setProperty("class", "muted_text")
        sub.setWordWrap(True)
        layout.addWidget(sub)

        for group_name, commands in self.QUICK_COMMANDS:
            grp_lbl = QLabel(group_name)
            grp_lbl.setProperty("class", "field_label")
            layout.addWidget(grp_lbl)

            for display, cmd in commands:
                btn = QPushButton(display)
                btn.setProperty("class", "btn_action")
                btn.setFont(get_mono_font(10))
                btn.setCursor(Qt.CursorShape.PointingHandCursor)
                btn.clicked.connect(lambda _c=False, text=cmd: self._insert_template(text))
                layout.addWidget(btn)

        layout.addStretch()

        kbd_hint = QLabel("History: Up / Down arrows cycle previously executed commands.")
        kbd_hint.setProperty("class", "muted_text")
        kbd_hint.setWordWrap(True)
        layout.addWidget(kbd_hint)

        return card

    def _sync_theme_icons(self, *_args: object) -> None:
        t = self._theme_mgr.tokens
        self.exec_btn.setIcon(render_icon("shell", t["surface"], 14))

    def _insert_template(self, command_text: str) -> None:
        self.cmd_input.setText(command_text)
        if hasattr(self.cmd_input, "setFocus"):
            self.cmd_input.setFocus()

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        """Handle Up/Down arrow key history cycling inside cmd_input."""
        if obj is self.cmd_input and hasattr(event, "type") and event.type() == QEvent.Type.KeyPress:
            key = event.key() if hasattr(event, "key") else None
            key_up = getattr(Qt.Key, "Key_Up", None) if hasattr(Qt, "Key") else None
            key_down = getattr(Qt.Key, "Key_Down", None) if hasattr(Qt, "Key") else None
            history = self.shell.history

            if key is not None and key == key_up and history:
                if self._history_cursor >= len(history):
                    self._draft_input = self.cmd_input.text()
                self._history_cursor = max(0, self._history_cursor - 1)
                self.cmd_input.setText(history[self._history_cursor])
                return True

            if key is not None and key == key_down and history:
                if self._history_cursor < len(history) - 1:
                    self._history_cursor += 1
                    self.cmd_input.setText(history[self._history_cursor])
                else:
                    self._history_cursor = len(history)
                    self.cmd_input.setText(self._draft_input)
                return True

        return super().eventFilter(obj, event)

    def _prompt_text(self) -> str:
        return self.shell.prompt

    def _color_for_kind(self, kind: str) -> str:
        t = self._theme_mgr.tokens
        if kind == "banner":
            return t["accent"]
        if kind == "prompt":
            return t["accent"]
        if kind == "warn":
            return t["warning"]
        if kind == "error":
            return t["error"]
        return t["text_primary"]

    def _append_html_line(self, kind: str, text: str) -> None:
        color = self._color_for_kind(kind)
        escaped = (
            text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace("\n", "<br>")
                .replace(" ", "&nbsp;")
        )
        html = f'<span style="color:{color}; font-family: JetBrains Mono, Menlo, monospace;">{escaped}</span>'
        self.terminal_output.append(html)
        sb = self.terminal_output.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _append_terminal(self, text: str, kind: str = "output") -> None:
        """Record and render styled text into the terminal output."""
        self._entries.append((kind, text))
        self._append_html_line(kind, text)

    def _rerender_entries(self) -> None:
        """Re-render buffered console lines using current Light/Dark ink tokens."""
        snapshot = list(self._entries)
        self.terminal_output.clear()
        for kind, text in snapshot:
            self._append_html_line(kind, text)

    def _print_banner(self) -> None:
        banner = (
            "+------------------------------------------------------+\n"
            "|         PRIME OS — Command-Line Shell v1.0           |\n"
            "|  Type 'help' for available commands.                 |\n"
            "+------------------------------------------------------+\n"
        )
        self._append_terminal(banner, kind="banner")

    def _on_execute(self) -> None:
        raw = self.cmd_input.text().strip()
        self.cmd_input.clear()
        self._draft_input = ""

        prompt = self._prompt_text()
        self._append_terminal(f"{prompt}{raw}", kind="prompt")

        if not raw:
            self._prompt_label.setText(self._prompt_text())
            return

        self._cmd_count += 1
        result = self.shell.execute(raw)
        self._history_cursor = len(self.shell.history)

        if result.clear_requested:
            self._on_clear()
            self._last_exit_code = 0
        elif result.exit_requested:
            self._append_terminal(result.output, kind="warn")
            self._append_terminal("", kind="output")
            self._last_exit_code = 0
            self._print_banner()
        else:
            if result.output:
                self._append_terminal(result.output, kind="output" if result.success else "error")
            if result.error:
                self._append_terminal(f"Error: {result.error}", kind="error")
            self._last_exit_code = 0 if result.success else 1

        self._prompt_label.setText(self._prompt_text())
        self._update_stat_cards()

    def _on_clear(self) -> None:
        """Clear terminal output and re-print banner."""
        self._entries.clear()
        self.terminal_output.clear()
        self._print_banner()

    def _update_stat_cards(self) -> None:
        user = self.shell.context.security_manager.current_username
        cwd = self.shell.context.file_system.pwd()

        self._stat_user.set_value(user)
        self._stat_cmds.set_value(str(self._cmd_count))
        self._stat_exit.set_value(str(self._last_exit_code))
        self._stat_cwd.set_value(cwd)

    def refresh(self) -> None:
        """Called by navigation system when page becomes active."""
        self._update_stat_cards()
        self._prompt_label.setText(self._prompt_text())
