"""Unix-style authorization engine for PRIME OS protection simulator."""

from typing import List, Set
from core.security.models import User, SecurityResource, AccessResult


def evaluate_access(
    user: User,
    resource: SecurityResource,
    operation: str,
    user_group_names: Set[str],
) -> AccessResult:
    """Evaluate access authorization using Unix permission class precedence.

    Precedence order:
    1. Account status: Disabled accounts are universally rejected.
    2. Administrator policy: Root/admin accounts bypass standard permission checks.
    3. Owner: If user owns the resource, evaluate ONLY owner permission bits.
    4. Group: If user belongs to the resource's owning group, evaluate ONLY group bits.
    5. Others: Fallback for all other users; evaluate ONLY others bits.
    """
    op_clean = operation.strip().lower()
    if op_clean not in ("read", "write", "execute", "r", "w", "x"):
        return AccessResult(
            allowed=False,
            user=user.username,
            resource=resource.name,
            requested_op=operation,
            permission_class="denied",
            permission_bits=f"{resource.permissions.to_symbolic()} ({resource.permissions.to_numeric()})",
            explanation=f"Invalid operation '{operation}'. Must be 'read', 'write', or 'execute'.",
        )

    # Standardize operation string
    op_name = "read" if op_clean in ("read", "r") else ("write" if op_clean in ("write", "w") else "execute")
    perm_bits_str = f"{resource.permissions.to_symbolic()} ({resource.permissions.to_numeric()})"

    # 1. Disabled account guard
    if not user.is_enabled:
        return AccessResult(
            allowed=False,
            user=user.username,
            resource=resource.name,
            requested_op=op_name,
            permission_class="denied",
            permission_bits=perm_bits_str,
            explanation=f"ACCESS DENIED: Account '{user.username}' is disabled by system administrator.",
        )

    # 2. Administrator policy override
    if user.is_admin:
        return AccessResult(
            allowed=True,
            user=user.username,
            resource=resource.name,
            requested_op=op_name,
            permission_class="admin",
            permission_bits=perm_bits_str,
            explanation=f"ACCESS GRANTED: User '{user.username}' has administrative privileges (root override).",
        )

    # 3. Owner precedence
    if user.username == resource.owner_username:
        allowed = resource.permissions.check("owner", op_name)
        status_word = "GRANTED" if allowed else "DENIED"
        return AccessResult(
            allowed=allowed,
            user=user.username,
            resource=resource.name,
            requested_op=op_name,
            permission_class="owner",
            permission_bits=perm_bits_str,
            explanation=(
                f"ACCESS {status_word}: User '{user.username}' is the resource owner. "
                f"Owner bit allows {op_name.upper()} = {allowed}."
            ),
        )

    # 4. Group precedence
    if resource.owning_group_name in user_group_names:
        allowed = resource.permissions.check("group", op_name)
        status_word = "GRANTED" if allowed else "DENIED"
        return AccessResult(
            allowed=allowed,
            user=user.username,
            resource=resource.name,
            requested_op=op_name,
            permission_class="group",
            permission_bits=perm_bits_str,
            explanation=(
                f"ACCESS {status_word}: User '{user.username}' belongs to owning group '{resource.owning_group_name}'. "
                f"Group bit allows {op_name.upper()} = {allowed}."
            ),
        )

    # 5. Others precedence
    allowed = resource.permissions.check("others", op_name)
    status_word = "GRANTED" if allowed else "DENIED"
    return AccessResult(
        allowed=allowed,
        user=user.username,
        resource=resource.name,
        requested_op=op_name,
        permission_class="others",
        permission_bits=perm_bits_str,
        explanation=(
            f"ACCESS {status_word}: User '{user.username}' is neither owner nor in group '{resource.owning_group_name}'. "
            f"Others/World bit allows {op_name.upper()} = {allowed}."
        ),
    )
