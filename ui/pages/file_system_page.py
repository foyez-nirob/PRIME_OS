"""Virtual File System page for PRIME OS."""

from typing import Optional, Dict, Any, List
from core.file_system.file_system import VirtualFileSystem, OperationRecord
from core.file_system.file_node import FileNode, FileNodeType
from core.file_system.exceptions import VFSError, RootDeletionError, DirectoryNotEmptyError
from ui.components.stat_card import StatCard
from ui.components.smooth_table import SmoothTableWidget
from ui.qt_compat import (
    Qt, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton, QFrame,
    QTableWidgetItem, QScrollArea, QSizePolicy, QTreeWidget, QTreeWidgetItem,
    QTextEdit, QMessageBox, QInputDialog, QAbstractItemView
)


class FileSystemPage(QWidget):
    """Virtual File System explorer and file manager for PRIME OS.

    Features:
    - Hierarchical directory tree with folder/file nodes
    - Breadcrumb navigation and path jump controls (Root, Parent)
    - File table with detailed metadata (Name, Type, Size, Modified)
    - Integrated text editor for reading and modifying virtual files
    - File operations toolbar: New Folder, New File, Rename, Delete, Save
    - Stat inspection card for deep inode / node metadata
    - Operation log tracking all VFS actions
    - Entirely in-memory: 0 real host files touched
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.vfs = VirtualFileSystem()
        self._selected_path: Optional[str] = None
        self._setup_initial_filesystem()
        self._setup_ui()
        self._refresh_all()

    def _setup_initial_filesystem(self) -> None:
        """Seed a clean educational directory structure."""
        try:
            self.vfs.mkdir("/bin")
            self.vfs.mkdir("/etc")
            self.vfs.mkdir("/home")
            self.vfs.mkdir("/home/user")
            self.vfs.mkdir("/home/user/projects")
            self.vfs.mkdir("/var")
            self.vfs.mkdir("/var/log")

            self.vfs.write(
                "/home/user/welcome.txt",
                "Welcome to PRIME OS Virtual File System!\n"
                "This in-memory filesystem implements hierarchical directories,\n"
                "absolute and relative path resolution, and full file CRUD operations.\n",
                create_if_missing=True
            )
            self.vfs.write(
                "/home/user/projects/main.c",
                "#include <stdio.h>\n\nint main() {\n    printf(\"Hello, PRIME OS!\\n\");\n    return 0;\n}\n",
                create_if_missing=True
            )
            self.vfs.write(
                "/var/log/system.log",
                "[00:00:01] Kernel initialized.\n"
                "[00:00:02] CPU Scheduler online (FCFS, SJF, RR).\n"
                "[00:00:03] Virtual Memory Manager mounted.\n"
                "[00:00:04] VFS ready.\n",
                create_if_missing=True
            )
            # Default to /home/user
            self.vfs.cd("/home/user")
        except Exception:
            pass

    # ------------------------------------------------------------------
    # UI Setup
    # ------------------------------------------------------------------

    def _setup_ui(self) -> None:
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame if hasattr(QFrame, "Shape") else 0)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        content = QWidget()
        content.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        self.content_layout = QVBoxLayout(content)
        self.content_layout.setContentsMargins(20, 16, 20, 24)
        self.content_layout.setSpacing(16)

        self._build_header()
        self._build_stat_cards()
        self._build_path_and_toolbar()
        self._build_explorer_section()
        self._build_editor_and_info_section()
        self._build_history_section()

        self.scroll_area.setWidget(content)
        outer_layout.addWidget(self.scroll_area)

    def _build_header(self) -> None:
        header_frame = QFrame()
        header_frame.setProperty("class", "card")
        header_layout = QVBoxLayout(header_frame)
        header_layout.setContentsMargins(16, 14, 16, 14)
        header_layout.setSpacing(4)

        title = QLabel("Virtual File System (VFS) — In-Memory File Manager")
        title.setStyleSheet("font-size: 18px; font-weight: 700; color: #0F172A;")
        desc = QLabel(
            "Simulate an educational Unix-like hierarchical file system completely inside memory. "
            "Navigate directory trees, create folders and files, read and edit virtual contents, and inspect metadata without touching host disk storage."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size: 13px; color: #475569;")

        header_layout.addWidget(title)
        header_layout.addWidget(desc)
        self.content_layout.addWidget(header_frame)

    def _build_stat_cards(self) -> None:
        cards_grid = QHBoxLayout()
        cards_grid.setSpacing(12)

        self.card_cwd = StatCard(
            title="WORKING DIRECTORY",
            value="/home/user",
            subtitle="Current active path",
            tag="pwd"
        )
        self.card_dirs = StatCard(
            title="DIRECTORIES",
            value="7",
            subtitle="Folders in tree",
            tag="Tree"
        )
        self.card_files = StatCard(
            title="FILES",
            value="3",
            subtitle="Virtual file nodes",
            tag="Tree"
        )
        self.card_bytes = StatCard(
            title="DATA STORED",
            value="420 bytes",
            subtitle="In-memory text length",
            tag="RAM"
        )

        cards_grid.addWidget(self.card_cwd)
        cards_grid.addWidget(self.card_dirs)
        cards_grid.addWidget(self.card_files)
        cards_grid.addWidget(self.card_bytes)
        self.content_layout.addLayout(cards_grid)

    def _build_path_and_toolbar(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        # Row 1: Path navigation bar
        path_row = QHBoxLayout()
        path_row.setSpacing(10)

        path_label = QLabel("Current Path:")
        path_label.setStyleSheet("font-weight: 700; color: #0F172A; font-size: 13px;")
        path_row.addWidget(path_label)

        self.label_current_path = QLabel("/home/user")
        self.label_current_path.setStyleSheet(
            "background: #F1F5F9; border: 1px solid #CBD5E1; padding: 6px 12px; "
            "border-radius: 6px; font-weight: 700; font-family: monospace; font-size: 13px; color: #1E293B;"
        )
        path_row.addWidget(self.label_current_path, stretch=1)

        btn_root = QPushButton("Root ( / )")
        btn_root.setStyleSheet(
            "background: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; padding: 6px 12px; border-radius: 6px; font-weight: 600;"
        )
        btn_root.clicked.connect(self._nav_root)
        path_row.addWidget(btn_root)

        btn_parent = QPushButton("Parent ( .. )")
        btn_parent.setStyleSheet(
            "background: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; padding: 6px 12px; border-radius: 6px; font-weight: 600;"
        )
        btn_parent.clicked.connect(self._nav_parent)
        path_row.addWidget(btn_parent)

        layout.addLayout(path_row)

        # Row 2: File Operations Toolbar
        tools_row = QHBoxLayout()
        tools_row.setSpacing(8)

        btn_new_dir = QPushButton("📁 New Folder")
        btn_new_dir.setStyleSheet(
            "background-color: #4F46E5; color: white; padding: 6px 14px; font-weight: 600; border-radius: 6px;"
        )
        btn_new_dir.clicked.connect(self._on_new_folder)
        tools_row.addWidget(btn_new_dir)

        btn_new_file = QPushButton("📄 New File")
        btn_new_file.setStyleSheet(
            "background-color: #0EA5E9; color: white; padding: 6px 14px; font-weight: 600; border-radius: 6px;"
        )
        btn_new_file.clicked.connect(self._on_new_file)
        tools_row.addWidget(btn_new_file)

        btn_rename = QPushButton("✏ Rename")
        btn_rename.setStyleSheet(
            "background-color: #F1F5F9; color: #1E293B; border: 1px solid #CBD5E1; padding: 6px 12px; border-radius: 6px; font-weight: 600;"
        )
        btn_rename.clicked.connect(self._on_rename)
        tools_row.addWidget(btn_rename)

        btn_delete = QPushButton("🗑 Delete")
        btn_delete.setStyleSheet(
            "background-color: #EF4444; color: white; padding: 6px 12px; border-radius: 6px; font-weight: 600;"
        )
        btn_delete.clicked.connect(self._on_delete)
        tools_row.addWidget(btn_delete)

        tools_row.addStretch()

        btn_refresh = QPushButton("↺ Refresh")
        btn_refresh.setStyleSheet(
            "background-color: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; padding: 6px 12px; border-radius: 6px; font-weight: 600;"
        )
        btn_refresh.clicked.connect(self._refresh_all)
        tools_row.addWidget(btn_refresh)

        layout.addLayout(tools_row)
        self.content_layout.addWidget(card)

    def _build_explorer_section(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        title = QLabel("Virtual Directory Tree & File Browser")
        title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        layout.addWidget(title)

        split_layout = QHBoxLayout()
        split_layout.setSpacing(14)

        # Left Column: Directory Tree Widget
        tree_col = QVBoxLayout()
        tree_label = QLabel("Directory Tree (Click to navigate)")
        tree_label.setStyleSheet("font-weight: 600; color: #334155; font-size: 12px;")
        tree_col.addWidget(tree_label)

        self.tree_widget = QTreeWidget()
        self.tree_widget.setHeaderLabels(["File System Hierarchy"])
        self.tree_widget.itemClicked.connect(self._on_tree_item_clicked)
        self.tree_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        tree_col.addWidget(self.tree_widget)
        split_layout.addLayout(tree_col, stretch=1)

        # Right Column: Current Directory Content Table
        list_col = QVBoxLayout()
        list_label = QLabel("Folder Contents (Double-click folder to open, click file to view)")
        list_label.setStyleSheet("font-weight: 600; color: #334155; font-size: 12px;")
        list_col.addWidget(list_label)

        self.table_files = SmoothTableWidget(0, 4)
        self.table_files.setHorizontalHeaderLabels(["Name", "Type", "Size", "Modified"])
        self.table_files.cellClicked.connect(self._on_table_cell_clicked)
        self.table_files.cellDoubleClicked.connect(self._on_table_cell_double_clicked)
        self.table_files.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        list_col.addWidget(self.table_files)
        split_layout.addLayout(list_col, stretch=2)

        layout.addLayout(split_layout)
        self.content_layout.addWidget(card)

    def _build_editor_and_info_section(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(14)

        # Left: File Content Editor
        editor_card = QFrame()
        editor_card.setProperty("class", "card")
        editor_layout = QVBoxLayout(editor_card)
        editor_layout.setContentsMargins(16, 14, 16, 14)
        editor_layout.setSpacing(10)

        editor_top = QHBoxLayout()
        self.label_editor_title = QLabel("File Content Editor — (No file selected)")
        self.label_editor_title.setStyleSheet("font-size: 14px; font-weight: 600; color: #0F172A;")
        editor_top.addWidget(self.label_editor_title)
        editor_top.addStretch()

        self.btn_save_file = QPushButton("💾 Save Content")
        self.btn_save_file.setStyleSheet(
            "background-color: #10B981; color: white; padding: 5px 14px; font-weight: 600; border-radius: 6px;"
        )
        self.btn_save_file.clicked.connect(self._save_file_content)
        self.btn_save_file.setEnabled(False)
        editor_top.addWidget(self.btn_save_file)
        editor_layout.addLayout(editor_top)

        self.text_editor = QTextEdit()
        self.text_editor.setPlaceholderText("Select a virtual file from the list or tree above to view and edit its content...")
        self.text_editor.setReadOnly(True)
        self.text_editor.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        editor_layout.addWidget(self.text_editor)

        row.addWidget(editor_card, stretch=2)

        # Right: File/Directory Metadata Inspector (stat)
        info_card = QFrame()
        info_card.setProperty("class", "card")
        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(16, 14, 16, 14)
        info_layout.setSpacing(10)

        info_title = QLabel("Node Metadata Inspector (stat)")
        info_title.setStyleSheet("font-size: 14px; font-weight: 600; color: #0F172A;")
        info_layout.addWidget(info_title)

        self.info_details = QLabel("Select any file or folder to view metadata properties.")
        self.info_details.setWordWrap(True)
        self.info_details.setStyleSheet(
            "background: #F8FAFC; border: 1px solid #E2E8F0; padding: 12px; border-radius: 6px; font-family: monospace; font-size: 12px; color: #334155;"
        )
        info_layout.addWidget(self.info_details)
        info_layout.addStretch()

        row.addWidget(info_card, stretch=1)

        self.content_layout.addLayout(row)

    def _build_history_section(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        title = QLabel("Operation History Log")
        title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        layout.addWidget(title)

        self.table_history = SmoothTableWidget(0, 5)
        self.table_history.setHorizontalHeaderLabels([
            "Time", "Operation", "Target Path", "Result", "Message"
        ])
        self.table_history.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        layout.addWidget(self.table_history)

        self.content_layout.addWidget(card)

    # ------------------------------------------------------------------
    # Tree & Table Refresh
    # ------------------------------------------------------------------

    def _refresh_all(self) -> None:
        """Full refresh of path label, directory tree, file list, stats, and history."""
        cwd_path = self.vfs.pwd()
        self.label_current_path.setText(cwd_path)
        self.card_cwd.set_value(cwd_path)

        self._refresh_tree()
        self._refresh_file_list()
        self._refresh_stats()
        self._refresh_history()

    def _refresh_tree(self) -> None:
        """Rebuild the visual directory hierarchy in tree widget."""
        self.tree_widget.clear()
        root_node = self.vfs.root

        root_item = QTreeWidgetItem(["/ (root)"])
        root_item.setData(0, Qt.ItemDataRole.UserRole if hasattr(Qt, "ItemDataRole") else 32, "/")
        self._populate_tree_children(root_node, root_item)
        self.tree_widget.addTopLevelItem(root_item)
        root_item.setExpanded(True)

    def _populate_tree_children(self, node: FileNode, parent_item: QTreeWidgetItem) -> None:
        """Recursively add children nodes to tree."""
        for child in node.children.values():
            prefix = "📁 " if child.is_directory else "📄 "
            item = QTreeWidgetItem([f"{prefix}{child.name}"])
            item.setData(0, Qt.ItemDataRole.UserRole if hasattr(Qt, "ItemDataRole") else 32, child.full_path)
            parent_item.addChild(item)
            if child.is_directory:
                item.setExpanded(True)
                self._populate_tree_children(child, item)

    def _refresh_file_list(self) -> None:
        """Populate current working directory contents in file table."""
        entries = self.vfs.ls()
        self.table_files.setRowCount(len(entries))

        for row, entry in enumerate(entries):
            icon = "📁 " if entry.is_directory else "📄 "
            type_str = "directory" if entry.is_directory else "file"
            name_item = QTableWidgetItem(f"{icon}{entry.name}")
            type_item = QTableWidgetItem(type_str)
            size_item = QTableWidgetItem(str(entry.size))
            mod_item = QTableWidgetItem(entry.modified_at.strftime("%H:%M:%S"))

            type_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            size_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            mod_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.table_files.setItem(row, 0, name_item)
            self.table_files.setItem(row, 1, type_item)
            self.table_files.setItem(row, 2, size_item)
            self.table_files.setItem(row, 3, mod_item)

    def _refresh_stats(self) -> None:
        """Compute counts of directories, files, and total stored bytes."""
        total_dirs = 0
        total_files = 0
        total_bytes = 0

        def traverse(node: FileNode) -> None:
            nonlocal total_dirs, total_files, total_bytes
            if node.is_directory:
                total_dirs += 1
                for ch in node.children.values():
                    traverse(ch)
            else:
                total_files += 1
                total_bytes += node.size

        traverse(self.vfs.root)
        self.card_dirs.set_value(str(total_dirs))
        self.card_files.set_value(str(total_files))
        self.card_bytes.set_value(f"{total_bytes} bytes")

    def _refresh_history(self) -> None:
        """Populate operation log table."""
        records = self.vfs.history
        self.table_history.setRowCount(len(records))

        for r, rec in enumerate(reversed(records)):
            time_item = QTableWidgetItem(rec.timestamp)
            op_item = QTableWidgetItem(rec.operation)
            path_item = QTableWidgetItem(rec.path)
            res_item = QTableWidgetItem("SUCCESS" if rec.success else "FAILED")
            msg_item = QTableWidgetItem(rec.message)

            time_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            op_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            res_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.table_history.setItem(r, 0, time_item)
            self.table_history.setItem(r, 1, op_item)
            self.table_history.setItem(r, 2, path_item)
            self.table_history.setItem(r, 3, res_item)
            self.table_history.setItem(r, 4, msg_item)

    # ------------------------------------------------------------------
    # User Interactions & Navigation
    # ------------------------------------------------------------------

    def _nav_root(self) -> None:
        self.vfs.cd("/")
        self._refresh_all()

    def _nav_parent(self) -> None:
        self.vfs.cd("..")
        self._refresh_all()

    def _on_tree_item_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        role = Qt.ItemDataRole.UserRole if hasattr(Qt, "ItemDataRole") else 32
        path = item.data(0, role)
        if not path:
            return
        node = self.vfs.get_node(path)
        if node is None:
            return
        self._selected_path = path

        if node.is_directory:
            self.vfs.cd(path)
            self._refresh_all()
            self._display_stat(path)
        else:
            self._open_file_in_editor(node)
            self._display_stat(path)

    def _on_table_cell_clicked(self, row: int, col: int) -> None:
        item = self.table_files.item(row, 0)
        if not item:
            return
        raw_name = item.text().replace("📁 ", "").replace("📄 ", "").strip()
        cwd = self.vfs.pwd()
        target_path = f"{cwd}/{raw_name}".replace("//", "/")
        self._selected_path = target_path
        self._display_stat(target_path)

        node = self.vfs.get_node(target_path)
        if node and not node.is_directory:
            self._open_file_in_editor(node)

    def _on_table_cell_double_clicked(self, row: int, col: int) -> None:
        item = self.table_files.item(row, 0)
        if not item:
            return
        raw_name = item.text().replace("📁 ", "").replace("📄 ", "").strip()
        cwd = self.vfs.pwd()
        target_path = f"{cwd}/{raw_name}".replace("//", "/")
        node = self.vfs.get_node(target_path)

        if node and node.is_directory:
            self.vfs.cd(target_path)
            self._refresh_all()
        elif node and not node.is_directory:
            self._open_file_in_editor(node)

    # ------------------------------------------------------------------
    # Editor & Stat Display
    # ------------------------------------------------------------------

    def _open_file_in_editor(self, node: FileNode) -> None:
        self._selected_path = node.full_path
        self.label_editor_title.setText(f"Editing: {node.full_path} ({node.size} characters)")
        self.text_editor.setReadOnly(False)
        self.text_editor.setPlainText(node.content)
        self.btn_save_file.setEnabled(True)

    def _save_file_content(self) -> None:
        if not self._selected_path:
            return
        content = self.text_editor.toPlainText()
        try:
            self.vfs.write(self._selected_path, content)
            self._refresh_all()
            self._display_stat(self._selected_path)
            self.label_editor_title.setText(f"Editing: {self._selected_path} — Saved {len(content)} chars (OK)")
        except VFSError as e:
            QMessageBox.warning(self, "Save Error", str(e))

    def _display_stat(self, path: str) -> None:
        node = self.vfs.get_node(path)
        if not node:
            return
        meta = node.stat()
        type_str = "DIRECTORY" if node.is_directory else "FILE"
        lines = [
            f"Name:          {meta.get('name')}",
            f"Type:          {type_str}",
            f"Full Path:     {meta.get('path')}",
            f"Size:          {meta.get('size')} characters",
            f"Items Count:   {meta.get('children_count', '—')}",
            f"Created At:    {meta.get('created')}",
            f"Modified At:   {meta.get('modified')}",
        ]
        self.info_details.setText("\n".join(lines))

    # ------------------------------------------------------------------
    # File Operations Toolbar Actions
    # ------------------------------------------------------------------

    def _on_new_folder(self) -> None:
        name, ok = QInputDialog.getText(self, "Create Folder", "Enter new directory name:")
        if not ok or not name.strip():
            return
        try:
            self.vfs.mkdir(name.strip())
            self._refresh_all()
        except VFSError as e:
            QMessageBox.warning(self, "Error Creating Directory", str(e))

    def _on_new_file(self) -> None:
        name, ok = QInputDialog.getText(self, "Create File", "Enter new file name:")
        if not ok or not name.strip():
            return
        try:
            new_file = self.vfs.touch(name.strip())
            self._refresh_all()
            self._open_file_in_editor(new_file)
        except VFSError as e:
            QMessageBox.warning(self, "Error Creating File", str(e))

    def _on_rename(self) -> None:
        if not self._selected_path:
            QMessageBox.warning(self, "Rename", "Please select a file or folder from the list or tree first.")
            return
        node = self.vfs.get_node(self._selected_path)
        if not node:
            return
        if node.is_root:
            QMessageBox.warning(self, "Rename", "The root directory cannot be renamed.")
            return

        new_name, ok = QInputDialog.getText(self, "Rename Node", f"Enter new name for '{node.name}':")
        if not ok or not new_name.strip():
            return

        try:
            renamed = self.vfs.rename(self._selected_path, new_name.strip())
            self._selected_path = renamed.full_path
            self._refresh_all()
            self._display_stat(renamed.full_path)
        except VFSError as e:
            QMessageBox.warning(self, "Rename Error", str(e))

    def _on_delete(self) -> None:
        if not self._selected_path:
            QMessageBox.warning(self, "Delete", "Please select a file or folder from the list or tree first.")
            return
        node = self.vfs.get_node(self._selected_path)
        if not node:
            return
        if node.is_root:
            QMessageBox.warning(self, "Delete Error", "Cannot delete the root directory.")
            return

        reply = QMessageBox.question(
            self, "Confirm Deletion",
            f"Are you sure you want to delete '{node.full_path}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            if node.is_directory:
                self.vfs.rmdir(node.full_path, recursive=True)
            else:
                self.vfs.rm(node.full_path)

            self._selected_path = None
            self.text_editor.clear()
            self.text_editor.setReadOnly(True)
            self.btn_save_file.setEnabled(False)
            self.label_editor_title.setText("File Content Editor — (No file selected)")
            self.info_details.setText("Select any file or folder to view metadata properties.")
            self._refresh_all()
        except VFSError as e:
            QMessageBox.warning(self, "Delete Error", str(e))
