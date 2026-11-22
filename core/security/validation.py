"""Input validation for Protection and Security simulator in PRIME OS."""

import re


class SecurityValidationError(ValueError):
    """Raised when security entity attributes are invalid."""


USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9_]{3,20}$")
GROUP_NAME_REGEX = re.compile(r"^[a-zA-Z0-9_]{2,20}$")


def validate_username(username: str) -> None:
    """Validate username: 3-20 characters, alphanumeric and underscore only."""
    if not username or not username.strip():
        raise SecurityValidationError("Username cannot be empty or whitespace.")
    if not USERNAME_REGEX.match(username):
        raise SecurityValidationError(
            f"Invalid username '{username}'. Must be 3–20 characters long and contain only letters, numbers, and underscores."
        )


def validate_group_name(group_name: str) -> None:
    """Validate group name: 2-20 characters, alphanumeric and underscore only."""
    if not group_name or not group_name.strip():
        raise SecurityValidationError("Group name cannot be empty or whitespace.")
    if not GROUP_NAME_REGEX.match(group_name):
        raise SecurityValidationError(
            f"Invalid group name '{group_name}'. Must be 2–20 characters long and contain only letters, numbers, and underscores."
        )


def validate_resource_name(name: str) -> None:
    """Validate resource name."""
    if not name or not name.strip():
        raise SecurityValidationError("Resource name cannot be empty.")
    if any(c in "\0" for c in name):
        raise SecurityValidationError("Resource name cannot contain null bytes.")
