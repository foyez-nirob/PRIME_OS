"""VirtualFileSystem — in-memory hierarchical file system for PRIME OS.

All operations are performed entirely in application memory.
No real files are created, modified, or deleted on the host computer.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Dict, Optional, Any

from core.file_system.file_node import FileNode, FileNodeType
from core.file_system.exceptions import (
    VFSError,
    FileNotFoundError,
    DirectoryNotFoundError,
    NotADirectoryError,
    NotAFileError,
    DuplicateNameError,
    InvalidNameError,
    InvalidPathError,
    DirectoryNotEmptyError,
    RootDeletionError,
    CircularReferenceError,
)


INVALID_NAME_CHARS = set("/\\\0")


def _validate_name(name: str) -> None:
    """Raise InvalidNameError if the node name is illegal."""
    if not name or not name.strip():
        raise InvalidNameError("Name cannot be empty or whitespace.")
    if any(c in INVALID_NAME_CHARS for c in name):
        raise InvalidNameError(f"Name '{name}' contains invalid characters (/, \\, or null byte).")
    if name in (".", ".."):
        raise InvalidNameError(f"Cannot use reserved name '{name}' as a file/directory name.")


class OperationRecord:
    """Log entry for a VFS operation."""

    def __init__(self, operation: str, path: str, success: bool, message: str) -> None:
        self.operation = operation
        self.path = path
        self.success = success
        self.message = message
        self.timestamp = datetime.now().strftime("%H:%M:%S")

    def __repr__(self) -> str:
        status = "OK" if self.success else "ERR"
        return f"[{self.timestamp}] {status} {self.operation} {self.path}: {self.message}"


class VirtualFileSystem:
    """In-memory virtual file system with Unix-style path semantics.

    Public API matches the shell-command methods described in the SRS:
        mkdir, touch, ls, cd, pwd, rm, rmdir, cat, write, rename, stat
    """

    def __init__(self) -> None:
        # Create root directory
        self._root = FileNode(name="/", node_type=FileNodeType.DIRECTORY, parent=None)
        self._cwd: FileNode = self._root          # current working directory
        self._history: List[OperationRecord] = []  # operation log

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def root(self) -> FileNode:
        return self._root

    @property
    def cwd(self) -> FileNode:
        return self._cwd

    @property
    def history(self) -> List[OperationRecord]:
        return list(self._history)

    # ------------------------------------------------------------------
    # Path Resolution
    # ------------------------------------------------------------------

    def _resolve(self, path: str, must_exist: bool = True) -> FileNode:
        """Resolve a path (absolute or relative) to a FileNode.

        Supports:
        - Absolute paths starting with '/'
        - Relative paths from cwd
        - '.' (current directory)
        - '..' (parent directory)

        Raises InvalidPathError or FileNotFoundError.
        """
        if not path:
            raise InvalidPathError("Path cannot be empty.")

        # Determine starting node
        if path.startswith("/"):
            node = self._root
            parts = [p for p in path.split("/") if p]
        else:
            node = self._cwd
            parts = [p for p in path.split("/") if p]

        for part in parts:
            if part == ".":
                continue
            elif part == "..":
                if node.parent is not None:
                    node = node.parent
                # At root: '..' stays at root
            else:
                if not node.is_directory:
                    raise InvalidPathError(f"'{node.full_path}' is a file, cannot traverse into it.")
                child = node.get_child(part)
                if child is None:
                    if must_exist:
                        raise FileNotFoundError(f"No such file or directory: '{path}' (component '{part}' not found).")
                    else:
                        raise FileNotFoundError(f"No such file or directory: '{path}'.")
                node = child

        return node

    def _resolve_parent_and_name(self, path: str) -> tuple[FileNode, str]:
        """Split a path into (parent_directory, final_name).

        Useful for creation operations (mkdir, touch).
        """
        if not path or not path.strip():
            raise InvalidNameError("Name cannot be empty or whitespace.")

        if len(path) > 1 and path.endswith("/"):
            path = path.rstrip("/")

        if "/" in path:
            last_slash = path.rfind("/")
            parent_path = path[:last_slash] or "/"
            name = path[last_slash + 1:]
            parent = self._resolve(parent_path)
            if not parent.is_directory:
                raise NotADirectoryError(f"'{parent_path}' is not a directory.")
        else:
            parent = self._cwd
            name = path

        _validate_name(name)
        return parent, name

    # ------------------------------------------------------------------
    # Directory Operations
    # ------------------------------------------------------------------

    def mkdir(self, path: str) -> FileNode:
        """Create a directory at the given path.

        The parent directory must already exist.

        Returns the new FileNode.
        Raises DuplicateNameError, InvalidNameError, NotADirectoryError.
        """
        parent, name = self._resolve_parent_and_name(path)

        if parent.has_child(name):
            self._log("mkdir", path, False, f"Name '{name}' already exists.")
            raise DuplicateNameError(f"A file or directory named '{name}' already exists in '{parent.full_path}'.")

        new_dir = FileNode(name=name, node_type=FileNodeType.DIRECTORY, parent=parent)
        parent.add_child(new_dir)
        self._log("mkdir", new_dir.full_path, True, f"Directory '{name}' created.")
        return new_dir

    def rmdir(self, path: str, recursive: bool = False) -> None:
        """Remove a directory.

        Args:
            path: Path to the directory.
            recursive: If True, also remove all contents (rm -r behaviour).
                       The UI must request explicit user confirmation before passing recursive=True.

        Raises:
            RootDeletionError if path resolves to root.
            DirectoryNotEmptyError if directory has children and recursive=False.
            NotADirectoryError if path is a file.
        """
        node = self._resolve(path)

        if node.is_root:
            self._log("rmdir", path, False, "Cannot remove root directory.")
            raise RootDeletionError("The root directory '/' cannot be removed.")
        if not node.is_directory:
            self._log("rmdir", path, False, f"'{path}' is a file, not a directory.")
            raise NotADirectoryError(f"'{path}' is a file. Use rm to delete files.")
        if node.child_count > 0 and not recursive:
            self._log("rmdir", path, False, "Directory is not empty.")
            raise DirectoryNotEmptyError(
                f"Directory '{path}' is not empty ({node.child_count} children). "
                f"Remove contents first, or use recursive removal."
            )

        parent = node.parent
        assert parent is not None, "Non-root node must have a parent."
        parent.remove_child(node.name)
        self._log("rmdir", path, True, f"Directory removed (recursive={recursive}).")

    def cd(self, path: str) -> FileNode:
        """Change the current working directory.

        Returns the new cwd FileNode.
        """
        node = self._resolve(path)
        if not node.is_directory:
            self._log("cd", path, False, f"'{path}' is not a directory.")
            raise NotADirectoryError(f"'{path}' is a file, not a directory. Cannot cd into a file.")

        # Check for circular reference (node is ancestor of cwd — not an issue for cd, just safety)
        self._cwd = node
        self._log("cd", node.full_path, True, f"Changed to '{node.full_path}'.")
        return node

    def pwd(self) -> str:
        """Return the current working directory path."""
        return self._cwd.full_path

    def ls(self, path: Optional[str] = None) -> List[FileNode]:
        """List contents of the given directory (or cwd if path is None).

        Returns list of FileNode sorted: directories first, then files, alphabetically.
        """
        target: FileNode
        if path is None or path == "." or path == "":
            target = self._cwd
        else:
            target = self._resolve(path)

        if not target.is_directory:
            self._log("ls", path or ".", False, "Not a directory.")
            raise NotADirectoryError(f"'{path}' is a file, not a directory.")

        children = list(target.children.values())
        dirs = sorted([c for c in children if c.is_directory], key=lambda n: n.name)
        files = sorted([c for c in children if c.is_file], key=lambda n: n.name)
        result = dirs + files
        self._log("ls", target.full_path, True, f"{len(result)} items listed.")
        return result

    # ------------------------------------------------------------------
    # File Operations
    # ------------------------------------------------------------------

    def touch(self, path: str) -> FileNode:
        """Create an empty file at the given path.

        The parent directory must exist.
        """
        parent, name = self._resolve_parent_and_name(path)

        if parent.has_child(name):
            self._log("touch", path, False, f"Name '{name}' already exists.")
            raise DuplicateNameError(f"A file or directory named '{name}' already exists in '{parent.full_path}'.")

        new_file = FileNode(name=name, node_type=FileNodeType.FILE, parent=parent)
        parent.add_child(new_file)
        self._log("touch", new_file.full_path, True, f"File '{name}' created.")
        return new_file

    def rm(self, path: str) -> None:
        """Remove a file. Raises NotAFileError if path is a directory."""
        node = self._resolve(path)
        if node.is_directory:
            self._log("rm", path, False, "Cannot rm a directory. Use rmdir.")
            raise NotAFileError(f"'{path}' is a directory. Use rmdir to remove directories.")

        parent = node.parent
        assert parent is not None
        parent.remove_child(node.name)
        self._log("rm", path, True, f"File '{node.name}' removed.")

    def cat(self, path: str) -> str:
        """Return the content of a file."""
        node = self._resolve(path)
        if node.is_directory:
            self._log("cat", path, False, "Cannot cat a directory.")
            raise NotAFileError(f"'{path}' is a directory, not a file.")
        self._log("cat", path, True, f"Read {node.size} characters.")
        return node.content

    def write(self, path: str, content: str, create_if_missing: bool = False) -> FileNode:
        """Write content to a file, updating its size and modification timestamp.

        Args:
            path: Path to the file.
            content: Content string to write (replaces existing content).
            create_if_missing: If True, creates the file if it doesn't exist.

        Returns the FileNode.
        """
        try:
            node = self._resolve(path)
        except FileNotFoundError:
            if create_if_missing:
                node = self.touch(path)
            else:
                self._log("write", path, False, "File not found.")
                raise

        if node.is_directory:
            self._log("write", path, False, "Cannot write to a directory.")
            raise NotAFileError(f"'{path}' is a directory, not a file.")

        node.content = content
        self._log("write", path, True, f"Wrote {len(content)} characters.")
        return node

    # ------------------------------------------------------------------
    # Rename
    # ------------------------------------------------------------------

    def rename(self, source_path: str, new_name: str) -> FileNode:
        """Rename a file or directory.

        Args:
            source_path: Existing path.
            new_name: New simple name (not a path).

        Raises InvalidNameError, DuplicateNameError, RootDeletionError.
        """
        node = self._resolve(source_path)

        if node.is_root:
            self._log("rename", source_path, False, "Cannot rename root.")
            raise RootDeletionError("The root directory cannot be renamed.")

        _validate_name(new_name)
        parent = node.parent
        assert parent is not None

        if parent.has_child(new_name) and new_name != node.name:
            self._log("rename", source_path, False, f"Name '{new_name}' already exists.")
            raise DuplicateNameError(f"Name '{new_name}' already exists in '{parent.full_path}'.")

        old_name = node.name
        parent.rename_child(old_name, new_name)
        self._log("rename", source_path, True, f"Renamed '{old_name}' to '{new_name}'.")
        return node

    # ------------------------------------------------------------------
    # Stat
    # ------------------------------------------------------------------

    def stat(self, path: str) -> Dict[str, Any]:
        """Return metadata dict for a file or directory."""
        node = self._resolve(path)
        self._log("stat", path, True, "Stat retrieved.")
        return node.stat()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _log(self, operation: str, path: str, success: bool, message: str) -> None:
        self._history.append(OperationRecord(
            operation=operation,
            path=path,
            success=success,
            message=message,
        ))

    def get_node(self, path: str) -> Optional[FileNode]:
        """Return a node for the given path, or None if it does not exist."""
        try:
            return self._resolve(path)
        except (FileNotFoundError, InvalidPathError, VFSError):
            return None

    def _is_ancestor(self, ancestor: FileNode, descendant: FileNode) -> bool:
        """Check whether ancestor is an ancestor-or-equal of descendant."""
        node: Optional[FileNode] = descendant
        while node is not None:
            if node is ancestor:
                return True
            node = node.parent
        return False
