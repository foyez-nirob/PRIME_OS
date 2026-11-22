"""FileNode — base data model for the Virtual File System in PRIME OS."""

import uuid
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, List, Any


class FileNodeType(Enum):
    """Type of a virtual filesystem node."""
    DIRECTORY = "directory"
    FILE = "file"


class FileNode:
    """Represents a single node (file or directory) in the virtual file system tree.

    This is a pure Python data structure — no PySide6 dependencies.
    """

    def __init__(
        self,
        name: str,
        node_type: FileNodeType,
        parent: Optional["FileNode"] = None,
    ) -> None:
        self.node_id: str = str(uuid.uuid4())
        self.name: str = name
        self.node_type: FileNodeType = node_type
        self.parent: Optional["FileNode"] = parent
        self.created_at: datetime = datetime.now()
        self.modified_at: datetime = datetime.now()

        # Directory-specific
        self._children: Dict[str, "FileNode"] = {}  # name -> FileNode

        # File-specific
        self._content: str = ""

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def is_directory(self) -> bool:
        return self.node_type == FileNodeType.DIRECTORY

    @property
    def is_file(self) -> bool:
        return self.node_type == FileNodeType.FILE

    @property
    def is_root(self) -> bool:
        return self.parent is None and self.is_directory

    @property
    def content(self) -> str:
        """Return file content. Always empty for directories."""
        return self._content if self.is_file else ""

    @content.setter
    def content(self, value: str) -> None:
        """Set file content and update modification timestamp."""
        if self.is_file:
            self._content = value
            self.modified_at = datetime.now()

    @property
    def size(self) -> int:
        """File size in characters (0 for directories)."""
        return len(self._content) if self.is_file else 0

    @property
    def children(self) -> Dict[str, "FileNode"]:
        """Dict of child nodes. Empty for files."""
        return dict(self._children)

    @property
    def child_count(self) -> int:
        """Number of direct children (for directories)."""
        return len(self._children)

    @property
    def full_path(self) -> str:
        """Compute absolute path from root."""
        parts = []
        node: Optional["FileNode"] = self
        while node is not None:
            if node.parent is None:
                # root
                break
            parts.append(node.name)
            node = node.parent
        if not parts:
            return "/"
        return "/" + "/".join(reversed(parts))

    # ------------------------------------------------------------------
    # Directory operations (internal — called by VirtualFileSystem)
    # ------------------------------------------------------------------

    def add_child(self, child: "FileNode") -> None:
        """Add a child node. Raises ValueError if name already exists."""
        if child.name in self._children:
            raise ValueError(f"Name '{child.name}' already exists in this directory.")
        self._children[child.name] = child
        child.parent = self
        self.modified_at = datetime.now()

    def remove_child(self, name: str) -> "FileNode":
        """Remove and return a child node by name. Raises KeyError if not found."""
        if name not in self._children:
            raise KeyError(f"'{name}' not found in directory '{self.name}'.")
        child = self._children.pop(name)
        child.parent = None
        self.modified_at = datetime.now()
        return child

    def get_child(self, name: str) -> Optional["FileNode"]:
        """Return a child by name, or None."""
        return self._children.get(name)

    def has_child(self, name: str) -> bool:
        return name in self._children

    def rename_child(self, old_name: str, new_name: str) -> None:
        """Rename a child entry. Caller must validate no duplicate."""
        if old_name not in self._children:
            raise KeyError(f"'{old_name}' not found.")
        if new_name in self._children and new_name != old_name:
            raise ValueError(f"Name '{new_name}' already exists.")
        child = self._children.pop(old_name)
        child.name = new_name
        self._children[new_name] = child
        self.modified_at = datetime.now()

    def directories(self) -> List["FileNode"]:
        return [c for c in self._children.values() if c.is_directory]

    def files(self) -> List["FileNode"]:
        return [c for c in self._children.values() if c.is_file]

    # ------------------------------------------------------------------
    # Metadata / introspection
    # ------------------------------------------------------------------

    def stat(self) -> Dict[str, Any]:
        """Return metadata for display."""
        info: Dict[str, Any] = {
            "name": self.name,
            "type": self.node_type.value,
            "path": self.full_path,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "modified_at": self.modified_at.strftime("%Y-%m-%d %H:%M:%S"),
        }
        if self.is_file:
            info["size_chars"] = self.size
        else:
            info["child_count"] = self.child_count
        return info

    def __repr__(self) -> str:
        type_char = "d" if self.is_directory else "f"
        return f"FileNode({type_char}, {self.full_path!r})"
