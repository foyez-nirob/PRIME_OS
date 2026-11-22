"""SecurityManager facade for PRIME OS protection and access control simulation."""

import uuid
from datetime import datetime
from typing import Dict, List, Optional, Set
from core.security.models import (
    User,
    Group,
    Permission,
    ResourceType,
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
from core.security.authentication import generate_salt, hash_password, verify_password
from core.security.authorization import evaluate_access


class SecurityManager:
    """Manages the full simulated security environment.

    Zero interaction with host operating-system accounts or filesystems.
    All credentials, memberships, resources, and audit entries are strictly simulated.
    """

    def __init__(self) -> None:
        self._users: Dict[str, User] = {}             # username -> User
        self._groups: Dict[str, Group] = {}           # group_name -> Group
        self._resources: Dict[str, SecurityResource] = {}  # resource_name -> SecurityResource
        self._audit_log: List[AuditEvent] = []
        self._current_user: Optional[User] = None

        self._bootstrap_default_environment()

    # ------------------------------------------------------------------
    # Bootstrap
    # ------------------------------------------------------------------

    def _bootstrap_default_environment(self) -> None:
        """Seed a clean educational security setup."""
        # 1. Default groups
        self.create_group("admin")
        self.create_group("students")
        self.create_group("guests")

        # 2. Default users
        root = self.create_user("root", "System Administrator", password="rootpassword", is_admin=True)
        student1 = self.create_user("student1", "Computer Science Student", password="studentpassword", is_admin=False)
        guest = self.create_user("guest", "Guest Visitor", password="guestpassword", is_admin=False)

        # 3. Add to groups
        self.add_user_to_group("root", "admin")
        self.add_user_to_group("student1", "students")
        self.add_user_to_group("guest", "guests")

        # 4. Default resources
        self.create_resource(
            name="/etc/shadow",
            resource_type=ResourceType.FILE,
            owner_username="root",
            owning_group_name="admin",
            permissions=Permission.from_numeric("600"),  # rw-------
            vfs_path="/etc/shadow"
        )
        self.create_resource(
            name="/home/student1/project.c",
            resource_type=ResourceType.FILE,
            owner_username="student1",
            owning_group_name="students",
            permissions=Permission.from_numeric("750"),  # rwxr-x---
            vfs_path="/home/student1/project.c"
        )
        self.create_resource(
            name="/var/log/syslog",
            resource_type=ResourceType.FILE,
            owner_username="root",
            owning_group_name="admin",
            permissions=Permission.from_numeric("644"),  # rw-r--r--
            vfs_path="/var/log/syslog"
        )
        self.create_resource(
            name="shared_doc.txt",
            resource_type=ResourceType.DOCUMENT,
            owner_username="student1",
            owning_group_name="students",
            permissions=Permission.from_numeric("664"),  # rw-rw-r--
        )

        # Default login as student1
        self._current_user = student1

    # ------------------------------------------------------------------
    # User Management
    # ------------------------------------------------------------------

    def create_user(
        self,
        username: str,
        display_name: str,
        password: str = "password",
        is_admin: bool = False,
    ) -> User:
        """Create a new simulated user account."""
        validate_username(username)
        if username in self._users:
            self._log_audit("SYSTEM", "USER_CREATE", username, "FAILED", f"Username '{username}' already exists.")
            raise SecurityValidationError(f"User with username '{username}' already exists.")

        salt = generate_salt()
        pwd_hash = hash_password(password, salt)
        user = User(
            user_id=str(uuid.uuid4()),
            username=username,
            display_name=display_name or username,
            is_enabled=True,
            is_admin=is_admin,
            salt=salt,
            password_hash=pwd_hash,
            created_at=datetime.now(),
        )
        self._users[username] = user
        self._log_audit("SYSTEM", "USER_CREATE", username, "SUCCESS", f"Created user '{username}' (admin={is_admin}).")
        return user

    def list_users(self) -> List[User]:
        return list(self._users.values())

    def get_user(self, username: str) -> Optional[User]:
        return self._users.get(username)

    def update_user(
        self,
        username: str,
        display_name: Optional[str] = None,
        is_enabled: Optional[bool] = None,
    ) -> User:
        user = self._users.get(username)
        if not user:
            raise SecurityValidationError(f"User '{username}' does not exist.")

        if display_name is not None:
            user.display_name = display_name
        if is_enabled is not None:
            if username == "root" and not is_enabled:
                raise SecurityValidationError("Cannot disable the primary administrator account 'root'.")
            user.is_enabled = is_enabled
            action = "USER_ENABLE" if is_enabled else "USER_DISABLE"
            self._log_audit(
                self.current_username, action, username, "SUCCESS",
                f"User '{username}' enabled={is_enabled}."
            )

        return user

    def delete_user(self, username: str) -> bool:
        if username not in self._users:
            raise SecurityValidationError(f"User '{username}' not found.")
        if username == "root":
            self._log_audit(self.current_username, "USER_DELETE", username, "FAILED", "Attempted to delete protected root.")
            raise SecurityValidationError("The protected administrator account 'root' cannot be deleted.")

        # Remove user from all groups
        for group in self._groups.values():
            group.member_user_ids.discard(self._users[username].user_id)

        # Remove from active session if current
        if self._current_user and self._current_user.username == username:
            self._current_user = self._users.get("root")

        del self._users[username]
        self._log_audit(self.current_username, "USER_DELETE", username, "SUCCESS", f"User '{username}' deleted.")
        return True

    def toggle_user_status(self, username: str) -> bool:
        user = self._users.get(username)
        if not user:
            raise SecurityValidationError(f"User '{username}' not found.")
        new_status = not user.is_enabled
        self.update_user(username, is_enabled=new_status)
        return new_status

    # ------------------------------------------------------------------
    # Group Management
    # ------------------------------------------------------------------

    def create_group(self, name: str) -> Group:
        validate_group_name(name)
        if name in self._groups:
            self._log_audit(self.current_username, "GROUP_CREATE", name, "FAILED", f"Group '{name}' already exists.")
            raise SecurityValidationError(f"Group '{name}' already exists.")

        group = Group(
            group_id=str(uuid.uuid4()),
            name=name,
            member_user_ids=set(),
            created_at=datetime.now(),
        )
        self._groups[name] = group
        self._log_audit(self.current_username, "GROUP_CREATE", name, "SUCCESS", f"Created group '{name}'.")
        return group

    def list_groups(self) -> List[Group]:
        return list(self._groups.values())

    def get_group(self, name: str) -> Optional[Group]:
        return self._groups.get(name)

    def add_user_to_group(self, username: str, group_name: str) -> bool:
        user = self._users.get(username)
        if not user:
            raise SecurityValidationError(f"User '{username}' does not exist.")
        group = self._groups.get(group_name)
        if not group:
            raise SecurityValidationError(f"Group '{group_name}' does not exist.")

        group.member_user_ids.add(user.user_id)
        user.group_ids.add(group.group_id)
        self._log_audit(
            self.current_username, "GROUP_ADD_MEMBER", f"{username} -> {group_name}", "SUCCESS",
            f"Added user '{username}' to group '{group_name}'."
        )
        return True

    def remove_user_from_group(self, username: str, group_name: str) -> bool:
        user = self._users.get(username)
        if not user:
            raise SecurityValidationError(f"User '{username}' does not exist.")
        group = self._groups.get(group_name)
        if not group:
            raise SecurityValidationError(f"Group '{group_name}' does not exist.")

        group.member_user_ids.discard(user.user_id)
        user.group_ids.discard(group.group_id)
        self._log_audit(
            self.current_username, "GROUP_REMOVE_MEMBER", f"{username} from {group_name}", "SUCCESS",
            f"Removed user '{username}' from group '{group_name}'."
        )
        return True

    def delete_group(self, group_name: str) -> bool:
        if group_name not in self._groups:
            raise SecurityValidationError(f"Group '{group_name}' not found.")
        if group_name == "admin":
            self._log_audit(self.current_username, "GROUP_DELETE", group_name, "FAILED", "Attempted to delete admin group.")
            raise SecurityValidationError("The protected group 'admin' cannot be deleted.")

        group_id = self._groups[group_name].group_id
        # Remove membership references
        for u in self._users.values():
            u.group_ids.discard(group_id)

        del self._groups[group_name]
        self._log_audit(self.current_username, "GROUP_DELETE", group_name, "SUCCESS", f"Group '{group_name}' deleted.")
        return True

    def get_user_group_names(self, username: str) -> Set[str]:
        user = self._users.get(username)
        if not user:
            return set()
        return {g.name for g in self._groups.values() if user.user_id in g.member_user_ids}

    # ------------------------------------------------------------------
    # Resource Management
    # ------------------------------------------------------------------

    def create_resource(
        self,
        name: str,
        resource_type: ResourceType,
        owner_username: str,
        owning_group_name: str,
        permissions: Optional[Permission] = None,
        vfs_path: Optional[str] = None,
    ) -> SecurityResource:
        validate_resource_name(name)
        if name in self._resources:
            raise SecurityValidationError(f"Resource '{name}' already exists.")
        if owner_username not in self._users:
            raise SecurityValidationError(f"Owner user '{owner_username}' does not exist.")
        if owning_group_name not in self._groups:
            raise SecurityValidationError(f"Owning group '{owning_group_name}' does not exist.")

        perms = permissions or Permission.from_numeric("644")
        resource = SecurityResource(
            resource_id=str(uuid.uuid4()),
            name=name,
            resource_type=resource_type,
            owner_username=owner_username,
            owning_group_name=owning_group_name,
            permissions=perms,
            vfs_path=vfs_path,
            created_at=datetime.now(),
        )
        self._resources[name] = resource
        self._log_audit(
            self.current_username, "RESOURCE_CREATE", name, "SUCCESS",
            f"Created resource '{name}' (owner={owner_username}, group={owning_group_name}, perms={perms.to_numeric()})."
        )
        return resource

    def list_resources(self) -> List[SecurityResource]:
        return list(self._resources.values())

    def get_resource(self, name: str) -> Optional[SecurityResource]:
        return self._resources.get(name)

    def change_resource_owner(self, resource_name: str, new_owner: str) -> SecurityResource:
        res = self._resources.get(resource_name)
        if not res:
            raise SecurityValidationError(f"Resource '{resource_name}' not found.")
        if new_owner not in self._users:
            raise SecurityValidationError(f"User '{new_owner}' does not exist.")

        old_owner = res.owner_username
        res.owner_username = new_owner
        self._log_audit(
            self.current_username, "CHOWN", resource_name, "SUCCESS",
            f"Changed owner of '{resource_name}' from '{old_owner}' to '{new_owner}'."
        )
        return res

    def change_resource_group(self, resource_name: str, new_group: str) -> SecurityResource:
        res = self._resources.get(resource_name)
        if not res:
            raise SecurityValidationError(f"Resource '{resource_name}' not found.")
        if new_group not in self._groups:
            raise SecurityValidationError(f"Group '{new_group}' does not exist.")

        old_group = res.owning_group_name
        res.owning_group_name = new_group
        self._log_audit(
            self.current_username, "CHGRP", resource_name, "SUCCESS",
            f"Changed group of '{resource_name}' from '{old_group}' to '{new_group}'."
        )
        return res

    def update_resource_permissions(self, resource_name: str, permissions: Permission) -> SecurityResource:
        res = self._resources.get(resource_name)
        if not res:
            raise SecurityValidationError(f"Resource '{resource_name}' not found.")

        old_p = res.permissions.to_numeric()
        res.permissions = permissions
        new_p = permissions.to_numeric()
        self._log_audit(
            self.current_username, "CHMOD", resource_name, "SUCCESS",
            f"Changed permissions of '{resource_name}' from {old_p} to {new_p} ({permissions.to_symbolic()})."
        )
        return res

    def delete_resource(self, resource_name: str) -> bool:
        if resource_name not in self._resources:
            raise SecurityValidationError(f"Resource '{resource_name}' not found.")
        del self._resources[resource_name]
        self._log_audit(self.current_username, "RESOURCE_DELETE", resource_name, "SUCCESS", f"Deleted resource '{resource_name}'.")
        return True

    # ------------------------------------------------------------------
    # Authentication & Session
    # ------------------------------------------------------------------

    @property
    def current_user(self) -> Optional[User]:
        return self._current_user

    @property
    def current_username(self) -> str:
        return self._current_user.username if self._current_user else "SYSTEM"

    def login(self, username: str, password: str) -> bool:
        user = self._users.get(username)
        if not user:
            self._log_audit(username, "AUTH_LOGIN", username, "FAILED", "Username not found.")
            return False

        if not user.is_enabled:
            self._log_audit(username, "AUTH_LOGIN", username, "DENIED", "Account is disabled.")
            return False

        if not verify_password(password, user.salt, user.password_hash):
            self._log_audit(username, "AUTH_LOGIN", username, "FAILED", "Invalid password credential.")
            return False

        self._current_user = user
        self._log_audit(username, "AUTH_LOGIN", username, "SUCCESS", "User authenticated and session started.")
        return True

    def logout(self) -> None:
        if self._current_user:
            uname = self._current_user.username
            self._current_user = None
            self._log_audit(uname, "AUTH_LOGOUT", uname, "SUCCESS", "User logged out.")

    def switch_user(self, username: str) -> bool:
        """Educational user switching shortcut for simulation testing."""
        user = self._users.get(username)
        if not user:
            return False
        self._current_user = user
        self._log_audit(username, "USER_SWITCH", username, "SUCCESS", f"Switched active session to '{username}'.")
        return True

    # ------------------------------------------------------------------
    # Authorization / Access Control Check
    # ------------------------------------------------------------------

    def check_access(self, username: str, resource_name: str, operation: str) -> AccessResult:
        """Run access-control check on the given user and resource."""
        user = self._users.get(username)
        if not user:
            res = AccessResult(
                allowed=False,
                user=username,
                resource=resource_name,
                requested_op=operation,
                permission_class="denied",
                permission_bits="--------- (000)",
                explanation=f"User '{username}' does not exist in security registry.",
            )
            self._log_audit(username, f"ACCESS_{operation.upper()}", resource_name, "DENIED", res.explanation)
            return res

        resource = self._resources.get(resource_name)
        if not resource:
            res = AccessResult(
                allowed=False,
                user=username,
                resource=resource_name,
                requested_op=operation,
                permission_class="denied",
                permission_bits="--------- (000)",
                explanation=f"Resource '{resource_name}' does not exist in security registry.",
            )
            self._log_audit(username, f"ACCESS_{operation.upper()}", resource_name, "DENIED", res.explanation)
            return res

        user_groups = self.get_user_group_names(username)
        result = evaluate_access(user, resource, operation, user_groups)

        audit_res = "SUCCESS" if result.allowed else "DENIED"
        self._log_audit(username, f"ACCESS_{operation.upper()}", resource_name, audit_res, result.explanation)
        return result

    # ------------------------------------------------------------------
    # Audit Log
    # ------------------------------------------------------------------

    @property
    def audit_log(self) -> List[AuditEvent]:
        return list(self._audit_log)

    def filter_audit_log(
        self,
        actor: Optional[str] = None,
        result: Optional[str] = None,
        action: Optional[str] = None,
    ) -> List[AuditEvent]:
        events = self._audit_log
        if actor and actor != "All":
            events = [e for e in events if e.actor == actor]
        if result and result != "All":
            events = [e for e in events if e.result == result]
        if action and action != "All":
            events = [e for e in events if action.lower() in e.action.lower()]
        return events

    def _log_audit(self, actor: str, action: str, target: str, result: str, details: str) -> None:
        """Record an audit event without passwords or sensitive secrets."""
        event = AuditEvent(
            event_id=str(uuid.uuid4())[:8],
            timestamp=datetime.now().strftime("%H:%M:%S"),
            actor=actor,
            action=action,
            target=target,
            result=result,
            details=details,
        )
        self._audit_log.append(event)
