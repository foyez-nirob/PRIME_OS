"""Unit tests for Protection and Security module in PRIME OS."""

import unittest
from core.security.models import (
    Permission,
    ResourceType,
    User,
    Group,
    SecurityResource,
    AccessResult,
)
from core.security.validation import (
    SecurityValidationError,
    validate_username,
    validate_group_name,
)
from core.security.authentication import hash_password, verify_password, generate_salt
from core.security.security_manager import SecurityManager


class TestProtectionAndSecurity(unittest.TestCase):
    """Comprehensive test suite for users, groups, permissions, access control, and audit logs."""

    def setUp(self) -> None:
        self.sm = SecurityManager()

    # 1. Create User
    def test_01_create_user(self) -> None:
        user = self.sm.create_user("alice", "Alice Johnson")
        self.assertEqual(user.username, "alice")
        self.assertEqual(user.display_name, "Alice Johnson")
        self.assertTrue(user.is_enabled)
        self.assertFalse(user.is_admin)
        self.assertIsNotNone(self.sm.get_user("alice"))

    # 2. Duplicate Username Rejection
    def test_02_duplicate_username_rejection(self) -> None:
        with self.assertRaises(SecurityValidationError):
            self.sm.create_user("root", "Duplicate Root")

    # 3. Delete User
    def test_03_delete_user(self) -> None:
        self.sm.create_user("temp_user", "Temporary")
        self.assertTrue(self.sm.delete_user("temp_user"))
        self.assertIsNone(self.sm.get_user("temp_user"))

    # 4. Enable and Disable User
    def test_04_enable_disable_user(self) -> None:
        self.sm.create_user("bob", "Bob")
        self.sm.update_user("bob", is_enabled=False)
        self.assertFalse(self.sm.get_user("bob").is_enabled)
        self.sm.update_user("bob", is_enabled=True)
        self.assertTrue(self.sm.get_user("bob").is_enabled)

    # 5. Protected Administrator Handling (Cannot delete or disable root)
    def test_05_protected_administrator(self) -> None:
        with self.assertRaises(SecurityValidationError):
            self.sm.delete_user("root")
        with self.assertRaises(SecurityValidationError):
            self.sm.update_user("root", is_enabled=False)

    # 6. Create Group
    def test_06_create_group(self) -> None:
        grp = self.sm.create_group("developers")
        self.assertEqual(grp.name, "developers")
        self.assertIsNotNone(self.sm.get_group("developers"))

    # 7. Add Group Member
    def test_07_add_group_member(self) -> None:
        self.sm.create_user("charlie", "Charlie")
        self.sm.create_group("coders")
        self.sm.add_user_to_group("charlie", "coders")
        grp_names = self.sm.get_user_group_names("charlie")
        self.assertIn("coders", grp_names)

    # 8. Remove Group Member
    def test_08_remove_group_member(self) -> None:
        self.sm.create_user("dave", "Dave")
        self.sm.create_group("testers")
        self.sm.add_user_to_group("dave", "testers")
        self.sm.remove_user_from_group("dave", "testers")
        grp_names = self.sm.get_user_group_names("dave")
        self.assertNotIn("testers", grp_names)

    # 9. Delete Group
    def test_09_delete_group(self) -> None:
        self.sm.create_group("temp_grp")
        self.assertTrue(self.sm.delete_group("temp_grp"))
        self.assertIsNone(self.sm.get_group("temp_grp"))

    # 10. Protected Group Deletion and Duplicate Group Rejection
    def test_10_protected_and_duplicate_group(self) -> None:
        with self.assertRaises(SecurityValidationError):
            self.sm.delete_group("admin")
        with self.assertRaises(SecurityValidationError):
            self.sm.create_group("students")

    # 11. Create Resource
    def test_11_create_resource(self) -> None:
        res = self.sm.create_resource(
            name="data.csv",
            resource_type=ResourceType.DOCUMENT,
            owner_username="student1",
            owning_group_name="students",
            permissions=Permission.from_numeric("644")
        )
        self.assertEqual(res.name, "data.csv")
        self.assertEqual(res.owner_username, "student1")
        self.assertEqual(res.owning_group_name, "students")

    # 12. Ownership Assignment
    def test_12_ownership_assignment(self) -> None:
        res = self.sm.get_resource("/etc/shadow")
        self.assertIsNotNone(res)
        self.assertEqual(res.owner_username, "root")
        self.assertEqual(res.owning_group_name, "admin")

    # 13. Ownership Change (chown / chgrp)
    def test_13_ownership_change(self) -> None:
        self.sm.change_resource_owner("shared_doc.txt", "root")
        res = self.sm.get_resource("shared_doc.txt")
        self.assertEqual(res.owner_username, "root")

        self.sm.change_resource_group("shared_doc.txt", "guests")
        self.assertEqual(res.owning_group_name, "guests")

    # 14. Permission Creation
    def test_14_permission_creation(self) -> None:
        p = Permission(
            owner_read=True, owner_write=True, owner_execute=True,
            group_read=True, group_write=False, group_execute=True,
            others_read=True, others_write=False, others_execute=False
        )
        self.assertEqual(p.to_numeric(), "754")
        self.assertEqual(p.to_symbolic(), "rwxr-xr--")

    # 15. Permission Update
    def test_15_permission_update(self) -> None:
        new_p = Permission.from_numeric("700")
        self.sm.update_resource_permissions("shared_doc.txt", new_p)
        res = self.sm.get_resource("shared_doc.txt")
        self.assertEqual(res.permissions.to_numeric(), "700")
        self.assertEqual(res.permissions.to_symbolic(), "rwx------")

    # 16. Symbolic Permission Conversion
    def test_16_symbolic_permission_conversion(self) -> None:
        p = Permission.from_symbolic("rwxr-xr--")
        self.assertEqual(p.to_numeric(), "754")
        self.assertEqual(p.to_symbolic(), "rwxr-xr--")
        with self.assertRaises(ValueError):
            Permission.from_symbolic("invalid")

    # 17. Numeric Permission Conversion
    def test_17_numeric_permission_conversion(self) -> None:
        p = Permission.from_numeric("640")
        self.assertEqual(p.to_symbolic(), "rw-r-----")
        self.assertTrue(p.owner_read)
        self.assertTrue(p.owner_write)
        self.assertFalse(p.owner_execute)
        self.assertTrue(p.group_read)
        self.assertFalse(p.group_write)
        self.assertFalse(p.others_read)
        with self.assertRaises(ValueError):
            Permission.from_numeric("999")

    # 18. Owner Read / Write / Execute Access
    def test_18_owner_access(self) -> None:
        # /home/student1/project.c has owner student1 with 750 (rwx)
        check_r = self.sm.check_access("student1", "/home/student1/project.c", "read")
        check_w = self.sm.check_access("student1", "/home/student1/project.c", "write")
        check_x = self.sm.check_access("student1", "/home/student1/project.c", "execute")
        self.assertTrue(check_r.allowed)
        self.assertTrue(check_w.allowed)
        self.assertTrue(check_x.allowed)
        self.assertEqual(check_r.permission_class, "owner")

    # 19. Group Read / Write / Execute Access
    def test_19_group_access(self) -> None:
        # Create student2 in students group
        self.sm.create_user("student2", "Student Two")
        self.sm.add_user_to_group("student2", "students")
        # /home/student1/project.c has group students with perms 750 (r-x: read=True, write=False, execute=True)
        check_r = self.sm.check_access("student2", "/home/student1/project.c", "read")
        check_w = self.sm.check_access("student2", "/home/student1/project.c", "write")
        check_x = self.sm.check_access("student2", "/home/student1/project.c", "execute")
        self.assertTrue(check_r.allowed)
        self.assertFalse(check_w.allowed)
        self.assertTrue(check_x.allowed)
        self.assertEqual(check_r.permission_class, "group")

    # 20. Others Read / Write / Execute Access
    def test_20_others_access(self) -> None:
        # guest is in guests group, not students, not owner
        # /home/student1/project.c has others perms --- (0)
        check_r = self.sm.check_access("guest", "/home/student1/project.c", "read")
        self.assertFalse(check_r.allowed)
        self.assertEqual(check_r.permission_class, "others")

        # /var/log/syslog has perms 644 (others read=True)
        check_syslog = self.sm.check_access("guest", "/var/log/syslog", "read")
        self.assertTrue(check_syslog.allowed)
        self.assertEqual(check_syslog.permission_class, "others")

    # 21. Owner Precedence over Group and Others
    def test_21_owner_precedence(self) -> None:
        # Configure resource where Owner has 0, Group has 7, Others has 7
        self.sm.create_resource(
            name="weird_file.txt",
            resource_type=ResourceType.FILE,
            owner_username="student1",
            owning_group_name="students",
            permissions=Permission.from_numeric("077")
        )
        # Even though group and others can read/write, owner has 0 -> MUST be DENIED!
        check = self.sm.check_access("student1", "weird_file.txt", "read")
        self.assertFalse(check.allowed)
        self.assertEqual(check.permission_class, "owner")

    # 22. Group Precedence over Others
    def test_22_group_precedence(self) -> None:
        # Owner=root, Group=students (perms: ---), Others (perms: rwx)
        self.sm.create_resource(
            name="group_denial.txt",
            resource_type=ResourceType.FILE,
            owner_username="root",
            owning_group_name="students",
            permissions=Permission.from_numeric("707")
        )
        # student1 is in students group: gets group perms (---), so DENIED even though Others is rwx!
        check = self.sm.check_access("student1", "group_denial.txt", "read")
        self.assertFalse(check.allowed)
        self.assertEqual(check.permission_class, "group")

    # 23. Denied Access returns structured details
    def test_23_denied_access_structure(self) -> None:
        check = self.sm.check_access("student1", "/etc/shadow", "read")
        self.assertFalse(check.allowed)
        self.assertEqual(check.user, "student1")
        self.assertEqual(check.resource, "/etc/shadow")
        self.assertIn("DENIED", check.explanation)

    # 24. Disabled-User Access Rejection
    def test_24_disabled_user_access_rejection(self) -> None:
        self.sm.update_user("student1", is_enabled=False)
        check = self.sm.check_access("student1", "/home/student1/project.c", "read")
        self.assertFalse(check.allowed)
        self.assertEqual(check.permission_class, "denied")
        self.assertIn("disabled", check.explanation.lower())

    # 25. Administrator Policy (Root bypass)
    def test_25_administrator_policy(self) -> None:
        # /etc/shadow has permissions 600 (owner root, group admin, others ---)
        # Root can access everything
        check = self.sm.check_access("root", "/etc/shadow", "read")
        self.assertTrue(check.allowed)
        self.assertEqual(check.permission_class, "admin")

    # 26. Authentication Success and Failure
    def test_26_authentication(self) -> None:
        self.assertTrue(self.sm.login("student1", "studentpassword"))
        self.assertEqual(self.sm.current_username, "student1")
        self.assertFalse(self.sm.login("student1", "wrongpassword"))
        self.assertFalse(self.sm.login("nonexistent", "somepwd"))

        # Disabled user login
        self.sm.update_user("guest", is_enabled=False)
        self.assertFalse(self.sm.login("guest", "guestpassword"))

    # 27. Audit Log Records Successful Operations
    def test_27_audit_log_success(self) -> None:
        initial_count = len(self.sm.audit_log)
        self.sm.create_user("eve", "Eve")
        self.assertGreater(len(self.sm.audit_log), initial_count)
        last_event = self.sm.audit_log[-1]
        self.assertEqual(last_event.action, "USER_CREATE")
        self.assertEqual(last_event.result, "SUCCESS")

    # 28. Audit Log Records Denied Operations
    def test_28_audit_log_denied(self) -> None:
        self.sm.check_access("guest", "/etc/shadow", "read")
        last_event = self.sm.audit_log[-1]
        self.assertEqual(last_event.result, "DENIED")
        self.assertIn("shadow", last_event.target)

    # 29. Passwords Never Appear in Audit Logs
    def test_29_passwords_never_in_logs(self) -> None:
        secret_pwd = "SuperSecretPassword123!"
        self.sm.create_user("frank", "Frank", password=secret_pwd)
        self.sm.login("frank", secret_pwd)
        for event in self.sm.audit_log:
            self.assertNotIn(secret_pwd, event.details)
            self.assertNotIn(secret_pwd, event.action)

    # 30. Invalid Resource / User / Group Handling
    def test_30_invalid_entities_handling(self) -> None:
        check = self.sm.check_access("ghost", "/etc/shadow", "read")
        self.assertFalse(check.allowed)
        self.assertEqual(check.permission_class, "denied")

        check_res = self.sm.check_access("root", "nonexistent_file", "read")
        self.assertFalse(check_res.allowed)

        with self.assertRaises(SecurityValidationError):
            validate_username("a")  # too short
        with self.assertRaises(SecurityValidationError):
            validate_group_name("x" * 25)  # too long


if __name__ == "__main__":
    unittest.main()
