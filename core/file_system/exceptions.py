"""Custom exceptions for the Virtual File System in PRIME OS."""


class VFSError(Exception):
    """Base exception for all Virtual File System errors."""


class FileNotFoundError(VFSError):
    """Raised when a file or directory path does not exist."""


class DirectoryNotFoundError(VFSError):
    """Raised when a directory is expected but the path does not exist."""


class NotADirectoryError(VFSError):
    """Raised when a directory is expected but a file was found."""


class NotAFileError(VFSError):
    """Raised when a file is expected but a directory was found."""


class DuplicateNameError(VFSError):
    """Raised when a name already exists among siblings."""


class InvalidNameError(VFSError):
    """Raised when a node name is empty, contains '/', or is otherwise illegal."""


class InvalidPathError(VFSError):
    """Raised when a path cannot be resolved (malformed or non-existent)."""


class DirectoryNotEmptyError(VFSError):
    """Raised when attempting to remove a non-empty directory without the recursive flag."""


class RootDeletionError(VFSError):
    """Raised when an operation attempts to delete the root directory."""


class CircularReferenceError(VFSError):
    """Raised when a move/rename would create a circular directory reference."""


class ReleaseTooMuchError(VFSError):
    """Raised when a process tries to release more resources than it holds."""
