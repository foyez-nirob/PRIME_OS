"""Interactive Shell orchestrator for PRIME OS."""

from typing import List, Optional
from core.shell.models import CommandResult, ShellContext
from core.shell.command_parser import parse_command_line
from core.shell.command_executor import CommandExecutor


class Shell:
    """PRIME OS command-line shell session.

    Connects terminal input directly to active simulation core modules.
    Zero execution of host commands — 100% simulated in user space.
    """

    def __init__(self, context: ShellContext) -> None:
        self.context = context
        self.executor = CommandExecutor(context)
        self._history: List[str] = []

    @property
    def history(self) -> List[str]:
        return list(self._history)

    @property
    def prompt(self) -> str:
        """Dynamic bash-style terminal prompt: username@prime:cwd$ """
        user = self.context.security_manager.current_username
        cwd = self.context.file_system.pwd()
        return f"{user}@prime:{cwd}$ "

    def execute(self, line: str) -> CommandResult:
        """Parse and execute a single command line string."""
        if not line or not line.strip():
            return CommandResult(success=True, output="")

        clean_line = line.strip()
        self._history.append(clean_line)

        try:
            cmd = parse_command_line(clean_line)
        except ValueError as e:
            return CommandResult(success=False, output="", error=str(e))

        if cmd is None:
            return CommandResult(success=True, output="")

        return self.executor.execute(cmd)
