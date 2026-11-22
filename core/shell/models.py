"""Data models for the Command-Line Shell in PRIME OS."""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from core.process.process_manager import ProcessManager
from core.file_system.file_system import VirtualFileSystem
from core.security.security_manager import SecurityManager
from core.memory.memory_manager import MemoryManager
from core.deadlock.resource_manager import ResourceManager
from core.disk.disk_scheduler import DiskScheduler


@dataclass
class CommandResult:
    """Result returned by executing a shell command."""
    success: bool
    output: str
    error: Optional[str] = None
    clear_requested: bool = False
    exit_requested: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "output": self.output,
            "error": self.error,
            "clear_requested": self.clear_requested,
            "exit_requested": self.exit_requested,
        }


@dataclass
class ParsedCommand:
    """Structured representation of a parsed command line."""
    raw_line: str
    name: str                           # Lowercase command name (e.g. 'ps', 'mkdir')
    args: List[str] = field(default_factory=list)        # Positional arguments
    options: Dict[str, str] = field(default_factory=dict) # Key-value flags e.g. {'name': 'p1', 'burst': '5'}
    flags: List[str] = field(default_factory=list)       # Boolean flags e.g. ['-r', '-l', '-h']


@dataclass
class ShellContext:
    """Execution context connecting the shell to active simulator core modules."""
    process_manager: ProcessManager
    file_system: VirtualFileSystem
    security_manager: SecurityManager
    memory_manager: Optional[MemoryManager] = None
    resource_manager: Optional[ResourceManager] = None
    disk_scheduler: DiskScheduler = field(default_factory=DiskScheduler)
