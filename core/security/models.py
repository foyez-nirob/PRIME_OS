"""Data models for Protection and Security simulator in PRIME OS."""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Set, List, Optional, Dict, Any, Union


class ResourceType(str, Enum):
    """Types of simulated protected resources."""
    FILE = "file"
    DIRECTORY = "directory"
    SYSTEM_DEVICE = "device"
    DOCUMENT = "document"


@dataclass
class Permission:
    """Unix-style 9-bit permission model with Owner, Group, and Others classes."""
    owner_read: bool = True
    owner_write: bool = True
    owner_execute: bool = False

    group_read: bool = True
    group_write: bool = False
    group_execute: bool = False

    others_read: bool = False
    others_write: bool = False
    others_execute: bool = False

    def to_symbolic(self) -> str:
        """Return 9-character symbolic representation e.g. 'rw-r-----'."""
        return (
            ("r" if self.owner_read else "-") +
            ("w" if self.owner_write else "-") +
            ("x" if self.owner_execute else "-") +
            ("r" if self.group_read else "-") +
            ("w" if self.group_write else "-") +
            ("x" if self.group_execute else "-") +
            ("r" if self.others_read else "-") +
            ("w" if self.others_write else "-") +
            ("x" if self.others_execute else "-")
        )

    def to_numeric(self) -> str:
        """Return 3-digit octal string e.g. '640'."""
        o = (4 if self.owner_read else 0) + (2 if self.owner_write else 0) + (1 if self.owner_execute else 0)
        g = (4 if self.group_read else 0) + (2 if self.group_write else 0) + (1 if self.group_execute else 0)
        u = (4 if self.others_read else 0) + (2 if self.others_write else 0) + (1 if self.others_execute else 0)
        return f"{o}{g}{u}"

    @classmethod
    def from_symbolic(cls, s: str) -> "Permission":
        """Parse 9-character symbolic string e.g. 'rwxr-xr--'."""
        s = s.strip()
        if len(s) != 9:
            raise ValueError(f"Symbolic permission must be 9 characters long, got {len(s)}: '{s}'.")
        return cls(
            owner_read=(s[0] == "r"),
            owner_write=(s[1] == "w"),
            owner_execute=(s[2] == "x"),
            group_read=(s[3] == "r"),
            group_write=(s[4] == "w"),
            group_execute=(s[5] == "x"),
            others_read=(s[6] == "r"),
            others_write=(s[7] == "w"),
            others_execute=(s[8] == "x"),
        )

    @classmethod
    def from_numeric(cls, num: Union[int, str]) -> "Permission":
        """Parse 3-digit octal number or string e.g. 754 or '754'."""
        s = str(num).strip()
        if len(s) != 3 or not s.isdigit():
            raise ValueError(f"Numeric permission must be a 3-digit octal string [0-7], got '{s}'.")
        digits = [int(c) for c in s]
        for d in digits:
            if not (0 <= d <= 7):
                raise ValueError(f"Octal digit out of range [0-7]: {d}")

        return cls(
            owner_read=bool(digits[0] & 4),
            owner_write=bool(digits[0] & 2),
            owner_execute=bool(digits[0] & 1),
            group_read=bool(digits[1] & 4),
            group_write=bool(digits[1] & 2),
            group_execute=bool(digits[1] & 1),
            others_read=bool(digits[2] & 4),
            others_write=bool(digits[2] & 2),
            others_execute=bool(digits[2] & 1),
        )

    def check(self, perm_class: str, operation: str) -> bool:
        """Check if perm_class ('owner', 'group', 'others') allows operation ('r', 'w', 'x')."""
        cls_lower = perm_class.lower().strip()
        op_lower = operation.lower().strip()

        if op_lower in ("r", "read"):
            if cls_lower == "owner": return self.owner_read
            if cls_lower == "group": return self.group_read
            if cls_lower == "others": return self.others_read
        elif op_lower in ("w", "write"):
            if cls_lower == "owner": return self.owner_write
            if cls_lower == "group": return self.group_write
            if cls_lower == "others": return self.others_write
        elif op_lower in ("x", "execute", "exec"):
            if cls_lower == "owner": return self.owner_execute
            if cls_lower == "group": return self.group_execute
            if cls_lower == "others": return self.others_execute

        return False


@dataclass
class User:
    """Simulated user account."""
    user_id: str
    username: str
    display_name: str
    group_ids: Set[str] = field(default_factory=set)
    is_enabled: bool = True
    is_admin: bool = False
    salt: str = ""
    password_hash: str = ""
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_id": self.user_id,
            "username": self.username,
            "display_name": self.display_name,
            "group_ids": list(self.group_ids),
            "is_enabled": self.is_enabled,
            "is_admin": self.is_admin,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        }


@dataclass
class Group:
    """Simulated user group."""
    group_id: str
    name: str
    member_user_ids: Set[str] = field(default_factory=set)
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "group_id": self.group_id,
            "name": self.name,
            "member_count": len(self.member_user_ids),
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        }


@dataclass
class SecurityResource:
    """Simulated protected resource."""
    resource_id: str
    name: str
    resource_type: ResourceType
    owner_username: str
    owning_group_name: str
    permissions: Permission = field(default_factory=Permission)
    vfs_path: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "resource_id": self.resource_id,
            "name": self.name,
            "resource_type": self.resource_type.value,
            "owner_username": self.owner_username,
            "owning_group_name": self.owning_group_name,
            "symbolic_perms": self.permissions.to_symbolic(),
            "numeric_perms": self.permissions.to_numeric(),
            "vfs_path": self.vfs_path,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        }


@dataclass
class AccessResult:
    """Result of an authorization check."""
    allowed: bool
    user: str
    resource: str
    requested_op: str                  # "read", "write", "execute"
    permission_class: str              # "owner", "group", "others", "admin", "denied"
    permission_bits: str              # e.g. "rw-r----- (640)"
    explanation: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "allowed": self.allowed,
            "user": self.user,
            "resource": self.resource,
            "requested_op": self.requested_op,
            "permission_class": self.permission_class,
            "permission_bits": self.permission_bits,
            "explanation": self.explanation,
        }


@dataclass
class AuditEvent:
    """Security audit log record."""
    event_id: str
    timestamp: str
    actor: str
    action: str
    target: str
    result: str                        # "SUCCESS", "DENIED", "FAILED"
    details: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "timestamp": self.timestamp,
            "actor": self.actor,
            "action": self.action,
            "target": self.target,
            "result": self.result,
            "details": self.details,
        }
