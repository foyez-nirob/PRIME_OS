"""Command execution dispatcher and implementations for PRIME OS Shell."""

from typing import List, Dict, Optional, Callable
from core.shell.models import ParsedCommand, CommandResult, ShellContext
from core.file_system.exceptions import VFSError
from core.disk.disk_scheduler import DiskScheduler
from core.disk.models import DiskConfig, Direction


class CommandExecutor:
    """Executes parsed shell commands against the active simulation environment."""

    def __init__(self, context: ShellContext) -> None:
        self.context = context
        self._history: List[str] = []

    def execute(self, cmd: ParsedCommand) -> CommandResult:
        """Route parsed command to appropriate handler."""
        self._history.append(cmd.raw_line)
        handler_name = f"_cmd_{cmd.name}"
        handler = getattr(self, handler_name, None)

        if handler is None:
            return CommandResult(
                success=False,
                output="",
                error=f"prime-sh: command not found: '{cmd.name}'. Type 'help' to view available commands.",
            )

        try:
            return handler(cmd)
        except Exception as e:
            return CommandResult(
                success=False,
                output="",
                error=f"Error executing '{cmd.name}': {e}",
            )

    # ------------------------------------------------------------------
    # General Commands
    # ------------------------------------------------------------------

    def _cmd_help(self, cmd: ParsedCommand) -> CommandResult:
        """Display help documentation."""
        if cmd.args:
            target = cmd.args[0].lower()
            detail = self.COMMAND_HELP_DETAILS.get(target)
            if detail:
                return CommandResult(success=True, output=detail)
            return CommandResult(
                success=False,
                output="",
                error=f"No detailed help found for '{target}'.",
            )

        help_text = (
            "PRIME OS Shell — Interactive Operating System Simulator CLI\n"
            "===========================================================\n\n"
            "General Commands:\n"
            "  help [cmd]          Display this guide or detailed syntax for a command\n"
            "  clear               Clear terminal window buffer\n"
            "  history             Show ordered command execution history\n"
            "  exit                Clear and reset the shell session\n\n"
            "Process Management:\n"
            "  ps                  List simulated processes and their current states\n"
            "  run [options]       Create/submit a simulated process (e.g. run --name p1 --burst 6)\n"
            "  kill <pid>          Terminate an eligible process by PID\n\n"
            "Virtual File System:\n"
            "  pwd                 Print current working directory\n"
            "  ls [path]           List directory contents (files and directories)\n"
            "  cd <path>           Change current working directory\n"
            "  mkdir <path>        Create a new simulated directory\n"
            "  touch <path>        Create an empty simulated file\n"
            "  cat <path>          Display contents of a simulated file\n"
            "  write <path> <text> Write text into a simulated file\n"
            "  rm <path>           Remove a file (use -r to remove a directory)\n\n"
            "Subsystem Status & Analytics:\n"
            "  whoami              Print active simulated user\n"
            "  security            Show simulated users, groups, and active session\n"
            "  memory              Display contiguous memory partitioning and utilization\n"
            "  disk [algo]         Run or inspect disk head scheduling simulation\n"
            "  deadlock            Display Banker's Algorithm safety state and vectors\n"
        )
        return CommandResult(success=True, output=help_text)

    def _cmd_clear(self, cmd: ParsedCommand) -> CommandResult:
        return CommandResult(success=True, output="", clear_requested=True)

    def _cmd_history(self, cmd: ParsedCommand) -> CommandResult:
        if not self._history:
            return CommandResult(success=True, output="No commands in history.")
        lines = [f"{i+1:4d}  {line}" for i, line in enumerate(self._history)]
        return CommandResult(success=True, output="\n".join(lines))

    def _cmd_exit(self, cmd: ParsedCommand) -> CommandResult:
        return CommandResult(
            success=True,
            output="Session terminated. Type commands to start a new session.",
            exit_requested=True
        )

    # ------------------------------------------------------------------
    # Process Management Commands
    # ------------------------------------------------------------------

    def _cmd_ps(self, cmd: ParsedCommand) -> CommandResult:
        pm = self.context.process_manager
        processes = pm.get_all_processes()
        if not processes:
            return CommandResult(success=True, output="No processes currently in system.")

        lines = [
            f"{'PID':<5} {'NAME':<16} {'STATE':<12} {'BURST':<7} {'ARRIVAL':<8} {'PRIORITY':<8}",
            "-" * 60
        ]
        for p in sorted(processes, key=lambda x: x.pid):
            lines.append(
                f"{p.pid:<5} {p.name:<16} {p.state.value:<12} {p.burst_time:<7} {p.arrival_time:<8} {p.priority:<8}"
            )
        return CommandResult(success=True, output="\n".join(lines))

    def _cmd_run(self, cmd: ParsedCommand) -> CommandResult:
        pm = self.context.process_manager

        # Parse options (--name, --burst, --arrival, --priority) or positional
        name = cmd.options.get("name") or cmd.options.get("n")
        burst_str = cmd.options.get("burst") or cmd.options.get("b")
        arrival_str = cmd.options.get("arrival") or cmd.options.get("a", "0")
        priority_str = cmd.options.get("priority") or cmd.options.get("p", "1")

        # Fallback to positional arguments: run <name> <burst> [arrival] [priority]
        if not name and cmd.args:
            name = cmd.args[0]
            if len(cmd.args) > 1:
                burst_str = cmd.args[1]
            if len(cmd.args) > 2:
                arrival_str = cmd.args[2]
            if len(cmd.args) > 3:
                priority_str = cmd.args[3]

        if not name:
            return CommandResult(
                success=False,
                output="",
                error="Usage: run --name <name> --burst <burst> [--arrival <arrival>] [--priority <priority>]\n"
                      "   or: run <name> <burst> [arrival] [priority]",
            )

        try:
            burst = int(burst_str) if burst_str else 1
            arrival = int(arrival_str) if arrival_str else 0
            priority = int(priority_str) if priority_str else 1
        except ValueError:
            return CommandResult(success=False, output="", error="Burst, arrival, and priority must be integers.")

        try:
            proc = pm.create_process(
                name=name,
                arrival_time=arrival,
                priority=priority,
                burst_time=burst,
            )
            return CommandResult(
                success=True,
                output=f"Process '{proc.name}' created with PID {proc.pid} in state {proc.state.value} (burst={burst}).",
            )
        except Exception as e:
            return CommandResult(success=False, output="", error=f"Failed to create process: {e}")

    def _cmd_kill(self, cmd: ParsedCommand) -> CommandResult:
        if not cmd.args:
            return CommandResult(success=False, output="", error="Usage: kill <pid>")
        try:
            pid = int(cmd.args[0])
        except ValueError:
            return CommandResult(success=False, output="", error=f"Invalid PID '{cmd.args[0]}'. Must be an integer.")

        pm = self.context.process_manager
        try:
            proc = pm.get_process(pid)
            if proc is None:
                return CommandResult(success=False, output="", error=f"Process PID {pid} not found.")
            from core.process.process_state import ProcessState
            if proc.state == ProcessState.NEW:
                pm.transition_process(pid, ProcessState.READY)
            proc = pm.terminate_process(pid)
            return CommandResult(
                success=True,
                output=f"Process PID {pid} ('{proc.name}') transitioned to {proc.state.value}.",
            )
        except Exception as e:
            return CommandResult(success=False, output="", error=f"Failed to terminate process {pid}: {e}")

    # ------------------------------------------------------------------
    # Virtual File System Commands
    # ------------------------------------------------------------------

    def _cmd_pwd(self, cmd: ParsedCommand) -> CommandResult:
        cwd = self.context.file_system.pwd()
        return CommandResult(success=True, output=cwd)

    def _cmd_ls(self, cmd: ParsedCommand) -> CommandResult:
        vfs = self.context.file_system
        path = cmd.args[0] if cmd.args else None
        try:
            nodes = vfs.ls(path)
            if not nodes:
                return CommandResult(success=True, output="(empty directory)")

            lines = [f"{'TYPE':<6} {'SIZE':<8} {'NAME'}"]
            for node in nodes:
                t_str = "DIR" if node.is_directory else "FILE"
                lines.append(f"{t_str:<6} {node.size:<8} {node.name}")
            return CommandResult(success=True, output="\n".join(lines))
        except VFSError as e:
            return CommandResult(success=False, output="", error=str(e))

    def _cmd_cd(self, cmd: ParsedCommand) -> CommandResult:
        if not cmd.args:
            target = "/home/user"
        else:
            target = cmd.args[0]

        vfs = self.context.file_system
        try:
            vfs.cd(target)
            return CommandResult(success=True, output=f"Directory changed to '{vfs.pwd()}'.")
        except VFSError as e:
            return CommandResult(success=False, output="", error=str(e))

    def _cmd_mkdir(self, cmd: ParsedCommand) -> CommandResult:
        if not cmd.args:
            return CommandResult(success=False, output="", error="Usage: mkdir <path>")
        vfs = self.context.file_system
        try:
            new_dir = vfs.mkdir(cmd.args[0])
            return CommandResult(success=True, output=f"Directory '{new_dir.name}' created at '{new_dir.full_path}'.")
        except VFSError as e:
            return CommandResult(success=False, output="", error=str(e))

    def _cmd_touch(self, cmd: ParsedCommand) -> CommandResult:
        if not cmd.args:
            return CommandResult(success=False, output="", error="Usage: touch <path>")
        vfs = self.context.file_system
        try:
            new_file = vfs.touch(cmd.args[0])
            return CommandResult(success=True, output=f"File '{new_file.name}' created at '{new_file.full_path}'.")
        except VFSError as e:
            return CommandResult(success=False, output="", error=str(e))

    def _cmd_cat(self, cmd: ParsedCommand) -> CommandResult:
        if not cmd.args:
            return CommandResult(success=False, output="", error="Usage: cat <path>")
        vfs = self.context.file_system
        try:
            content = vfs.cat(cmd.args[0])
            return CommandResult(success=True, output=content)
        except VFSError as e:
            return CommandResult(success=False, output="", error=str(e))

    def _cmd_write(self, cmd: ParsedCommand) -> CommandResult:
        if len(cmd.args) < 2:
            return CommandResult(success=False, output="", error="Usage: write <path> <text content>")
        path = cmd.args[0]
        content = " ".join(cmd.args[1:])
        vfs = self.context.file_system
        try:
            node = vfs.write(path, content, create_if_missing=True)
            return CommandResult(success=True, output=f"Wrote {len(content)} characters to '{node.full_path}'.")
        except VFSError as e:
            return CommandResult(success=False, output="", error=str(e))

    def _cmd_rm(self, cmd: ParsedCommand) -> CommandResult:
        if not cmd.args:
            return CommandResult(success=False, output="", error="Usage: rm [-r] <path>")
        is_recursive = ("-r" in cmd.flags or "r" in cmd.flags or "--recursive" in cmd.options)
        target = cmd.args[0]
        vfs = self.context.file_system
        try:
            node = vfs.get_node(target)
            if node and node.is_directory:
                vfs.rmdir(target, recursive=is_recursive)
                return CommandResult(success=True, output=f"Directory '{target}' removed.")
            else:
                vfs.rm(target)
                return CommandResult(success=True, output=f"File '{target}' removed.")
        except VFSError as e:
            return CommandResult(success=False, output="", error=str(e))

    # ------------------------------------------------------------------
    # Subsystem Information Commands
    # ------------------------------------------------------------------

    def _cmd_whoami(self, cmd: ParsedCommand) -> CommandResult:
        user = self.context.security_manager.current_user
        if user:
            role = "admin" if user.is_admin else "standard"
            return CommandResult(success=True, output=f"{user.username} (role: {role})")
        return CommandResult(success=True, output="guest (not logged in)")

    def _cmd_security(self, cmd: ParsedCommand) -> CommandResult:
        sm = self.context.security_manager
        users = sm.list_users()
        groups = sm.list_groups()
        lines = [
            f"Active Session: {sm.current_username}",
            f"Total Users:    {len(users)} ({', '.join(u.username for u in users)})",
            f"Total Groups:   {len(groups)} ({', '.join(g.name for g in groups)})",
        ]
        return CommandResult(success=True, output="\n".join(lines))

    def _cmd_memory(self, cmd: ParsedCommand) -> CommandResult:
        mm = self.context.memory_manager
        if not mm:
            return CommandResult(success=False, output="", error="Memory manager not attached to shell context.")
        stats = mm.get_statistics()
        lines = [
            f"Total Memory:         {stats.total_memory} KB",
            f"Allocated:            {stats.total_allocated} KB ({stats.memory_utilization:.1f}%)",
            f"Free Memory:          {stats.total_free} KB in {stats.free_block_count} hole(s)",
            f"Largest Free Block:   {stats.largest_free_block} KB",
            f"Active Allocations:   {stats.allocated_block_count} blocks",
        ]
        return CommandResult(success=True, output="\n".join(lines))

    def _cmd_disk(self, cmd: ParsedCommand) -> CommandResult:
        algo = cmd.args[0].upper() if cmd.args else "FCFS"
        scheduler = self.context.disk_scheduler
        cfg = DiskScheduler.STANDARD_EXAMPLE

        try:
            res = scheduler.run(algo, cfg)
            lines = [
                f"Disk Algorithm:       {res.algorithm_name}",
                f"Head Range:           [{res.config.min_cylinder}, {res.config.max_cylinder}]",
                f"Initial Head:         {res.config.initial_head}",
                f"Service Order:        {', '.join(str(x) for x in res.service_order)}",
                f"Total Head Movement:  {res.total_movement} cylinders",
                f"Average Seek:         {res.average_movement:.1f} cylinders/req",
            ]
            return CommandResult(success=True, output="\n".join(lines))
        except Exception as e:
            return CommandResult(success=False, output="", error=f"Disk scheduling error: {e}")

    def _cmd_deadlock(self, cmd: ParsedCommand) -> CommandResult:
        rm = self.context.resource_manager
        if not rm or not rm.is_configured:
            return CommandResult(success=False, output="", error="Deadlock resource manager not configured.")
        state = rm.state
        safety = rm.check_safety()
        status_word = "SAFE" if safety.is_safe else "UNSAFE / DEADLOCK"
        seq_str = " -> ".join(safety.safe_sequence) if safety.is_safe else "None"
        lines = [
            f"Safety Status:    {status_word}",
            f"Safe Sequence:    {seq_str}",
            f"Available Vector: {dict(zip(state.resource_names, state.available))}",
            f"Processes:        {', '.join(state.process_names)}",
        ]
        return CommandResult(success=True, output="\n".join(lines))

    COMMAND_HELP_DETAILS: Dict[str, str] = {
        "ps": "ps\n  List all active simulated processes, their PIDs, names, states, and burst times.",
        "run": "run --name <name> --burst <burst> [--arrival <arrival>] [--priority <priority>]\n  Create and submit a process to ProcessManager.",
        "kill": "kill <pid>\n  Terminate an active or ready process by its numeric process ID.",
        "mkdir": "mkdir <path>\n  Create a virtual directory in the in-memory filesystem.",
        "touch": "touch <path>\n  Create an empty virtual file in the in-memory filesystem.",
        "cat": "cat <path>\n  Display contents of a virtual file.",
        "write": "write <path> <text>\n  Write text content to a virtual file.",
        "rm": "rm [-r] <path>\n  Remove a virtual file (or directory if -r).",
        "ls": "ls [path]\n  List contents of the current or specified virtual directory.",
        "cd": "cd <path>\n  Change current working directory in the virtual filesystem.",
        "pwd": "pwd\n  Print current working directory path.",
        "whoami": "whoami\n  Print username and role of the current simulated session user.",
        "memory": "memory\n  Display contiguous memory partition metrics and allocation summary.",
        "disk": "disk [algorithm]\n  Run disk scheduling simulation (FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK).",
        "deadlock": "deadlock\n  Inspect Banker's Algorithm safety state, available resources, and safe sequence.",
    }
