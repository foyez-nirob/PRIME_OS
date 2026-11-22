"""Protection and Security package for PRIME OS."""

from core.security.models import (
    ResourceType,
    Permission,
    User,
    Group,
    SecurityResource,
    AccessResult,
    AuditEvent,
)
from core.security.validation import (
    SecurityValidationError,
    validate_username,
    validate_group_name,
    validate_resource_name,
)
from core.security.authentication import (
    generate_salt,
    hash_password,
    verify_password,
)
from core.security.authorization import evaluate_access
from core.security.security_manager import SecurityManager

__all__ = [
    "ResourceType",
    "Permission",
    "User",
    "Group",
    "SecurityResource",
    "AccessResult",
    "AuditEvent",
    "SecurityValidationError",
    "validate_username",
    "validate_group_name",
    "validate_resource_name",
    "generate_salt",
    "hash_password",
    "verify_password",
    "evaluate_access",
    "SecurityManager",
]
