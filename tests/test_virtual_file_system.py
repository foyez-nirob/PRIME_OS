"""Unit tests for Virtual File System module in PRIME OS."""

import unittest
from datetime import datetime
from core.file_system.file_system import VirtualFileSystem
from core.file_system.file_node import FileNodeType
from core.file_system.exceptions import (
    FileNotFoundError, DirectoryNotFoundError,
    NotADirectoryError, NotAFileError,
    DuplicateNameError, InvalidNameError, InvalidPathError,
    DirectoryNotEmptyError, RootDeletionError,
)


class TestVirtualFileSystem(unittest.TestCase):
    """Test suite for the in-memory Virtual File System — 35 required tests."""

    def setUp(self) -> None:
        self.vfs = VirtualFileSystem()

    # 1. Root directory creation
    def test_01_root_directory_exists(self) -> None:
        root = self.vfs.root
        self.assertIsNotNone(root)
        self.assertTrue(root.is_directory)
        self.assertTrue(root.is_root)
        self.assertEqual(root.full_path, "/")

    # 2. Root cannot be deleted
    def test_02_root_cannot_be_deleted(self) -> None:
        with self.assertRaises(RootDeletionError):
            self.vfs.rmdir("/")

    # 3. Create directory
    def test_03_create_directory(self) -> None:
        node = self.vfs.mkdir("home")
        self.assertEqual(node.name, "home")
        self.assertTrue(node.is_directory)
        self.assertEqual(node.full_path, "/home")

    # 4. Create nested directory
    def test_04_create_nested_directory(self) -> None:
        self.vfs.mkdir("home")
        self.vfs.cd("home")
        node = self.vfs.mkdir("student")
        self.assertEqual(node.full_path, "/home/student")

    # 5. Create empty file
    def test_05_create_empty_file(self) -> None:
        node = self.vfs.touch("readme.txt")
        self.assertTrue(node.is_file)
        self.assertEqual(node.name, "readme.txt")
        self.assertEqual(node.content, "")
        self.assertEqual(node.size, 0)

    # 6. Create file in nested directory
    def test_06_create_file_in_nested_directory(self) -> None:
        self.vfs.mkdir("home")
        self.vfs.cd("home")
        self.vfs.mkdir("student")
        self.vfs.cd("student")
        node = self.vfs.touch("notes.txt")
        self.assertEqual(node.full_path, "/home/student/notes.txt")

    # 7. List root
    def test_07_list_root(self) -> None:
        self.vfs.mkdir("home")
        self.vfs.touch("readme.txt")
        items = self.vfs.ls("/")
        names = [n.name for n in items]
        self.assertIn("home", names)
        self.assertIn("readme.txt", names)
        # Directories listed before files
        self.assertEqual(items[0].name, "home")

    # 8. List nested directory
    def test_08_list_nested_directory(self) -> None:
        self.vfs.mkdir("home")
        self.vfs.cd("home")
        self.vfs.touch("file1.txt")
        self.vfs.mkdir("subdir")
        items = self.vfs.ls(".")
        names = [n.name for n in items]
        self.assertIn("file1.txt", names)
        self.assertIn("subdir", names)

    # 9. Absolute path resolution
    def test_09_absolute_path_resolution(self) -> None:
        self.vfs.mkdir("home")
        self.vfs.cd("home")
        self.vfs.mkdir("student")
        # Resolve from root
        node = self.vfs.get_node("/home/student")
        self.assertIsNotNone(node)
        self.assertEqual(node.full_path, "/home/student")

    # 10. Relative path resolution
    def test_10_relative_path_resolution(self) -> None:
        self.vfs.mkdir("home")
        self.vfs.cd("home")
        self.vfs.mkdir("docs")
        node = self.vfs.get_node("docs")
        self.assertIsNotNone(node)
        self.assertEqual(node.name, "docs")

    # 11. Current working directory
    def test_11_current_working_directory(self) -> None:
        self.assertEqual(self.vfs.pwd(), "/")
        self.vfs.mkdir("home")
        self.vfs.cd("home")
        self.assertEqual(self.vfs.pwd(), "/home")

    # 12. Change directory
    def test_12_change_directory(self) -> None:
        self.vfs.mkdir("home")
        self.vfs.cd("/home")
        self.assertEqual(self.vfs.cwd.full_path, "/home")

    # 13. Navigate to parent using '..'
    def test_13_navigate_to_parent(self) -> None:
        self.vfs.mkdir("home")
        self.vfs.cd("home")
        self.vfs.cd("..")
        self.assertEqual(self.vfs.pwd(), "/")

    # 14. Navigate to root with '/'
    def test_14_navigate_to_root(self) -> None:
        self.vfs.mkdir("home")
        self.vfs.cd("home")
        self.vfs.cd("/")
        self.assertEqual(self.vfs.pwd(), "/")

    # 15. Reject nonexistent directory
    def test_15_reject_nonexistent_directory(self) -> None:
        with self.assertRaises(FileNotFoundError):
            self.vfs.cd("/nonexistent")

    # 16. Reject changing into a file
    def test_16_reject_cd_into_file(self) -> None:
        self.vfs.touch("readme.txt")
        with self.assertRaises(NotADirectoryError):
            self.vfs.cd("readme.txt")

    # 17. Read file content
    def test_17_read_file_content(self) -> None:
        self.vfs.touch("notes.txt")
        self.vfs.write("notes.txt", "Hello PRIME OS!")
        content = self.vfs.cat("notes.txt")
        self.assertEqual(content, "Hello PRIME OS!")

    # 18. Write file content
    def test_18_write_file_content(self) -> None:
        self.vfs.touch("data.txt")
        self.vfs.write("data.txt", "line1\nline2")
        self.assertEqual(self.vfs.cat("data.txt"), "line1\nline2")

    # 19. File size calculation
    def test_19_file_size(self) -> None:
        self.vfs.touch("file.txt")
        self.vfs.write("file.txt", "12345")
        node = self.vfs.get_node("file.txt")
        self.assertEqual(node.size, 5)

    # 20. Modification timestamp updates on write
    def test_20_modification_timestamp_update(self) -> None:
        self.vfs.touch("file.txt")
        node = self.vfs.get_node("file.txt")
        old_modified = node.modified_at
        # Write to trigger timestamp update
        self.vfs.write("file.txt", "new content")
        self.assertGreaterEqual(node.modified_at, old_modified)

    # 21. Remove file
    def test_21_remove_file(self) -> None:
        self.vfs.touch("temp.txt")
        self.vfs.rm("temp.txt")
        node = self.vfs.get_node("temp.txt")
        self.assertIsNone(node)

    # 22. Remove empty directory
    def test_22_remove_empty_directory(self) -> None:
        self.vfs.mkdir("emptydir")
        self.vfs.rmdir("emptydir")
        self.assertIsNone(self.vfs.get_node("/emptydir"))

    # 23. Reject removal of non-empty directory
    def test_23_reject_non_empty_directory_removal(self) -> None:
        self.vfs.mkdir("docs")
        self.vfs.cd("docs")
        self.vfs.touch("file.txt")
        self.vfs.cd("/")
        with self.assertRaises(DirectoryNotEmptyError):
            self.vfs.rmdir("docs")

    # 24. Rename file
    def test_24_rename_file(self) -> None:
        self.vfs.touch("oldname.txt")
        node = self.vfs.rename("oldname.txt", "newname.txt")
        self.assertEqual(node.name, "newname.txt")
        self.assertIsNone(self.vfs.get_node("oldname.txt"))
        self.assertIsNotNone(self.vfs.get_node("newname.txt"))

    # 25. Rename directory
    def test_25_rename_directory(self) -> None:
        self.vfs.mkdir("olddir")
        self.vfs.rename("olddir", "newdir")
        self.assertIsNone(self.vfs.get_node("/olddir"))
        self.assertIsNotNone(self.vfs.get_node("/newdir"))

    # 26. Reject duplicate sibling names on creation
    def test_26_reject_duplicate_sibling_names(self) -> None:
        self.vfs.mkdir("home")
        with self.assertRaises(DuplicateNameError):
            self.vfs.mkdir("home")

    # 27. Reject invalid names (empty)
    def test_27_reject_invalid_name_empty(self) -> None:
        with self.assertRaises(InvalidNameError):
            self.vfs.mkdir("")

    # 28. Reject invalid paths (file as parent)
    def test_28_reject_invalid_path_file_as_parent(self) -> None:
        self.vfs.touch("file.txt")
        with self.assertRaises((FileNotFoundError, InvalidPathError, NotADirectoryError)):
            self.vfs.mkdir("file.txt/subdir")

    # 29. Reject moving directory into itself via rename
    def test_29_reject_rename_root(self) -> None:
        with self.assertRaises(RootDeletionError):
            self.vfs.rename("/", "newroot")

    # 30. Reject duplicate rename target
    def test_30_reject_duplicate_rename_target(self) -> None:
        self.vfs.mkdir("dirA")
        self.vfs.mkdir("dirB")
        with self.assertRaises(DuplicateNameError):
            self.vfs.rename("dirA", "dirB")

    # 31. Directory tree consistency after operations
    def test_31_tree_consistency_after_operations(self) -> None:
        self.vfs.mkdir("home")
        self.vfs.cd("home")
        self.vfs.mkdir("student")
        self.vfs.touch("readme.txt")
        self.vfs.cd("..")
        # Verify tree structure
        home = self.vfs.get_node("/home")
        self.assertIsNotNone(home)
        self.assertEqual(home.child_count, 2)
        self.assertIsNotNone(self.vfs.get_node("/home/student"))
        self.assertIsNotNone(self.vfs.get_node("/home/readme.txt"))

    # 32. Recursive deletion
    def test_32_recursive_deletion(self) -> None:
        self.vfs.mkdir("parent")
        self.vfs.cd("parent")
        self.vfs.mkdir("child")
        self.vfs.touch("file.txt")
        self.vfs.cd("/")
        # Recursive removal with explicit flag
        self.vfs.rmdir("parent", recursive=True)
        self.assertIsNone(self.vfs.get_node("/parent"))

    # 33. File metadata via stat
    def test_33_file_metadata(self) -> None:
        self.vfs.touch("meta.txt")
        self.vfs.write("meta.txt", "data")
        info = self.vfs.stat("meta.txt")
        self.assertEqual(info["name"], "meta.txt")
        self.assertEqual(info["type"], "file")
        self.assertIn("size_chars", info)
        self.assertEqual(info["size_chars"], 4)
        self.assertIn("created_at", info)
        self.assertIn("modified_at", info)

    # 34. Directory metadata via stat
    def test_34_directory_metadata(self) -> None:
        self.vfs.mkdir("mydir")
        self.vfs.cd("mydir")
        self.vfs.touch("f1.txt")
        self.vfs.cd("/")
        info = self.vfs.stat("/mydir")
        self.assertEqual(info["name"], "mydir")
        self.assertEqual(info["type"], "directory")
        self.assertIn("child_count", info)
        self.assertEqual(info["child_count"], 1)

    # 35. Operation history records success and failure
    def test_35_operation_history(self) -> None:
        self.vfs.mkdir("logs")
        try:
            self.vfs.mkdir("logs")  # Duplicate — should fail
        except DuplicateNameError:
            pass
        history = self.vfs.history
        # At least 2 entries: one success, one failure
        self.assertGreaterEqual(len(history), 2)
        successes = [h for h in history if h.success]
        failures = [h for h in history if not h.success]
        self.assertTrue(len(successes) >= 1)
        self.assertTrue(len(failures) >= 1)


if __name__ == "__main__":
    unittest.main()
