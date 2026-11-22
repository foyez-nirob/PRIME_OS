"""Virtual File System core module for PRIME OS.

This module implements a fully in-memory simulated file system.
It does NOT create, modify, or access any real files on the host computer.
"""

from core.file_system.file_node import FileNodeType, FileNode
from core.file_system.exceptions import (
    VFSError, FileNotFoundError as VFSFileNotFoundError,
    DirectoryNotFoundError, NotADirectoryError as VFSNotADirectoryError,
    NotAFileError, DuplicateNameError, InvalidNameError, InvalidPathError,
    DirectoryNotEmptyError, RootDeletionError, CircularReferenceError,
    ReleaseTooMuchError,
)
from core.file_system.file_system import VirtualFileSystem

__all__ = [
    "FileNodeType",
    "FileNode",
    "VirtualFileSystem",
    "VFSError",
    "VFSFileNotFoundError",
    "DirectoryNotFoundError",
    "VFSNotADirectoryError",
    "NotAFileError",
    "DuplicateNameError",
    "InvalidNameError",
    "InvalidPathError",
    "DirectoryNotEmptyError",
    "RootDeletionError",
    "CircularReferenceError",
]
