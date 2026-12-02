"""Virtual File System page for PRIME OS."""

from typing import Optional
from core.file_system.file_system import VirtualFileSystem
from core.file_system.file_node import FileNode
from core.file_system.exceptions import VFSError
from ui.components.stat_card import StatCard
from ui.components.telemetry_strip import TelemetryStrip
from ui.components.smooth_table import SmoothTableWidget
from ui.components.icons import render_icon
from ui.themes.theme_manager import ThemeManager, get_mono_font
from ui.qt_compat import (
    Qt, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QTableWidgetItem, QHeaderView, QScrollArea, QSplitter, QSizePolicy,
    QTreeWidget, QTreeWidgetItem, QTextEdit, QMessageBox, QInputDialog,
    QColor, QSize
)


class FileSystemPage(QWidget):
    """Virtual File System explorer and file manager (Two-Tier Desktop Split)."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.vfs = VirtualFileSystem()
        self._selected_path: Optional[str] = None
        self._theme_mgr = ThemeManager.get_instance()
        self._setup_initial_filesystem()
        self._setup_ui()
        self._theme_mgr.theme_changed.connect(self._on_theme_changed)
        self._refresh_all()

    def _on_theme_changed(self, *_args: object) -> None:
        self._sync_theme_icons()
        self._refresh_tree()
        self._refresh_file_list()
        self._refresh_history()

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
            self.vfs.cd("/home/user")
        except Exception:
            pass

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
        self.content_layout.setContentsMargins(20, 18, 20, 20)
        self.content_layout.setSpacing(14)

        self._build_stat_cards()
        self._build_path_and_toolbar()
        self._build_explorer_section()
        self._build_editor_and_info_section()
        self._build_history_section()

        self.scroll_area.setWidget(content)
        outer_layout.addWidget(self.scroll_area)
        self._sync_theme_icons()

    def _build_stat_cards(self) -> None:
        self.card_cwd = StatCard(title="Working Dir", value="/home/user", subtitle="Active path")
        self.card_dirs = StatCard(title="Directories", value="7", subtitle="Folders")
        self.card_files = StatCard(title="Files", value="3", subtitle="Inodes")
        self.card_bytes = StatCard(title="Stored Data", value="420 bytes", subtitle="In-memory")

        strip = TelemetryStrip([
            self.card_cwd,
            self.card_dirs,
            self.card_files,
            self.card_bytes,
        ])
        self.content_layout.addWidget(strip)

    def _build_path_and_toolbar(self) -> None:
        card = QFrame()
        card.setProperty("class", "content_card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        # Row 1: Path breadcrumb bar
        path_row = QHBoxLayout()
        path_row.setSpacing(8)

        path_label = QLabel("Path")
        path_label.setProperty("class", "field_label")
        path_row.addWidget(path_label)

        self.label_current_path = QLabel("/home/user")
        self.label_current_path.setProperty("class", "mono_well")
        path_row.addWidget(self.label_current_path, stretch=1)

        btn_root = QPushButton("Root (/)")
        btn_root.setProperty("class", "btn_secondary")
        btn_root.clicked.connect(self._nav_root)
        path_row.addWidget(btn_root)

        btn_parent = QPushButton("Parent (..)")
        btn_parent.setProperty("class", "btn_secondary")
        btn_parent.clicked.connect(self._nav_parent)
        path_row.addWidget(btn_parent)

        layout.addLayout(path_row)

        div = QFrame()
        div.setProperty("class", "hairline_h")
        layout.addWidget(div)

        # Row 2: Vector File Operations Toolbar
        tools_row = QHBoxLayout()
        tools_row.setSpacing(8)

        self.btn_new_dir = QPushButton("New Folder")
        self.btn_new_dir.setProperty("class", "btn_primary")
        self.btn_new_dir.setIconSize(QSize(14, 14))
        self.btn_new_dir.clicked.connect(self._on_new_folder)
        tools_row.addWidget(self.btn_new_dir)

        self.btn_new_file = QPushButton("New File")
        self.btn_new_file.setProperty("class", "btn_secondary")
        self.btn_new_file.setIconSize(QSize(14, 14))
        self.btn_new_file.clicked.connect(self._on_new_file)
        tools_row.addWidget(self.btn_new_file)

        btn_rename = QPushButton("Rename")
        btn_rename.setProperty("class", "btn_secondary")
        btn_rename.clicked.connect(self._on_rename)
        tools_row.addWidget(btn_rename)

        btn_delete = QPushButton("Delete")
        btn_delete.setProperty("class", "btn_danger")
        btn_delete.clicked.connect(self._on_delete)
        tools_row.addWidget(btn_delete)

        tools_row.addStretch()

        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.setProperty("class", "btn_ghost")
        self.btn_refresh.setIconSize(QSize(14, 14))
        self.btn_refresh.clicked.connect(self._refresh_all)
        tools_row.addWidget(self.btn_refresh)

        layout.addLayout(tools_row)
        self.content_layout.addWidget(card)

    def _build_explorer_section(self) -> None:
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        # Left (34%): Directory Tree
        tree_card = QFrame()
        tree_card.setProperty("class", "content_card")
        tree_card.setMinimumWidth(210)
        tree_layout = QVBoxLayout(tree_card)
        tree_layout.setContentsMargins(14, 12, 14, 14)
        tree_layout.setSpacing(8)

        tree_label = QLabel("Directory Tree")
        tree_label.setProperty("class", "section_title")
        tree_layout.addWidget(tree_label)

        self.tree_widget = QTreeWidget()
        self.tree_widget.setHeaderLabels(["Hierarchy"])
        self.tree_widget.itemClicked.connect(self._on_tree_item_clicked)
        self.tree_widget.setMinimumHeight(210)
        self.tree_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        tree_layout.addWidget(self.tree_widget)
        splitter.addWidget(tree_card)

        # Right (66%): Folder Contents Table
        list_card = QFrame()
        list_card.setProperty("class", "content_card")
        list_card.setMinimumWidth(380)
        list_layout = QVBoxLayout(list_card)
        list_layout.setContentsMargins(14, 12, 14, 14)
        list_layout.setSpacing(8)

        list_hdr = QHBoxLayout()
        list_label = QLabel("Folder Contents")
        list_label.setProperty("class", "section_title")
        list_hdr.addWidget(list_label)
        list_hdr.addStretch()
        hint_lbl = QLabel("Click to inspect · Double-click folder to enter")
        hint_lbl.setProperty("class", "muted_text")
        list_hdr.addWidget(hint_lbl)
        list_layout.addLayout(list_hdr)

        self.table_files = SmoothTableWidget(0, 4)
        self.table_files.setHorizontalHeaderLabels(["Name", "Type", "Size", "Modified"])
        self.table_files.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in (1, 2, 3):
            self.table_files.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.table_files.verticalHeader().setVisible(False)
        self.table_files.cellClicked.connect(self._on_table_cell_clicked)
        self.table_files.cellDoubleClicked.connect(self._on_table_cell_double_clicked)
        self.table_files.setMinimumHeight(210)
        self.table_files.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        list_layout.addWidget(self.table_files)
        splitter.addWidget(list_card)

        splitter.setStretchFactor(0, 34)
        splitter.setStretchFactor(1, 66)
        self.content_layout.addWidget(splitter)

    def _build_editor_and_info_section(self) -> None:
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        # Left (62%): File Content Editor
        editor_card = QFrame()
        editor_card.setProperty("class", "content_card")
        editor_card.setMinimumWidth(360)
        editor_layout = QVBoxLayout(editor_card)
        editor_layout.setContentsMargins(14, 12, 14, 14)
        editor_layout.setSpacing(8)

        editor_top = QHBoxLayout()
        self.label_editor_title = QLabel("File Content Editor — (No file selected)")
        self.label_editor_title.setProperty("class", "section_title")
        self.label_editor_title.setWordWrap(True)
        editor_top.addWidget(self.label_editor_title, stretch=1)

        self.btn_save_file = QPushButton("Save Content")
        self.btn_save_file.setProperty("class", "btn_primary")
        self.btn_save_file.setIconSize(QSize(14, 14))
        self.btn_save_file.clicked.connect(self._save_file_content)
        self.btn_save_file.setEnabled(False)
        editor_top.addWidget(self.btn_save_file)
        editor_layout.addLayout(editor_top)

        self.text_editor = QTextEdit()
        self.text_editor.setFont(get_mono_font(12))
        self.text_editor.setPlaceholderText("Select a virtual file above to view and edit its contents...")
        self.text_editor.setReadOnly(True)
        self.text_editor.setMinimumHeight(150)
        self.text_editor.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        editor_layout.addWidget(self.text_editor)

        splitter.addWidget(editor_card)

        # Right (38%): Node Metadata Inspector
        info_card = QFrame()
        info_card.setProperty("class", "content_card")
        info_card.setMinimumWidth(230)
        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(14, 12, 14, 14)
        info_layout.setSpacing(8)

        info_title = QLabel("Node Metadata (stat)")
        info_title.setProperty("class", "section_title")
        info_layout.addWidget(info_title)

        self.info_details = QLabel("Select any file or folder to view metadata properties.")
        self.info_details.setWordWrap(True)
        self.info_details.setProperty("class", "mono_well")
        self.info_details.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        info_layout.addWidget(self.info_details, stretch=1)

        splitter.addWidget(info_card)
        splitter.setStretchFactor(0, 62)
        splitter.setStretchFactor(1, 38)
        self.content_layout.addWidget(splitter)

    def _build_history_section(self) -> None:
        card = QFrame()
        card.setProperty("class", "content_card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.setSpacing(8)

        title = QLabel("Operation History Log")
        title.setProperty("class", "section_title")
        layout.addWidget(title)

        self.table_history = SmoothTableWidget(0, 5)
        self.table_history.setHorizontalHeaderLabels([
            "Time", "Operation", "Target Path", "Result", "Message"
        ])
        for c in (0, 1, 3):
            self.table_history.horizontalHeader().setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
        self.table_history.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table_history.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.table_history.verticalHeader().setVisible(False)
        self.table_history.setMinimumHeight(140)
        self.table_history.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        layout.addWidget(self.table_history)

        self.content_layout.addWidget(card)

    def _sync_theme_icons(self, *_args: object) -> None:
        t = self._theme_mgr.tokens
        self.btn_new_dir.setIcon(render_icon("folder", t["surface"], 14))
        self.btn_new_file.setIcon(render_icon("file", t["text_primary"], 14))
        self.btn_refresh.setIcon(render_icon("reset", t["text_secondary"], 14))
        self.btn_save_file.setIcon(render_icon("check", t["surface"], 14))

    def refresh(self) -> None:
        """Refresh view when navigated to."""
        self._refresh_all()

    def _refresh_all(self) -> None:
        cwd_path = self.vfs.pwd()
        self.label_current_path.setText(cwd_path)
        self.card_cwd.set_value(cwd_path)

        self._refresh_tree()
        self._refresh_file_list()
        self._refresh_stats()
        self._refresh_history()

    def _refresh_tree(self) -> None:
        self.tree_widget.clear()
        root_node = self.vfs.root
        t = self._theme_mgr.tokens
        folder_icon = render_icon("folder", t["accent"], 14)

        root_item = QTreeWidgetItem(["/ (root)"])
        root_item.setIcon(0, folder_icon)
        role = Qt.ItemDataRole.UserRole if hasattr(Qt, "ItemDataRole") else 32
        root_item.setData(0, role, "/")
        self._populate_tree_children(root_node, root_item)
        self.tree_widget.addTopLevelItem(root_item)
        root_item.setExpanded(True)

    def _populate_tree_children(self, node: FileNode, parent_item: QTreeWidgetItem) -> None:
        t = self._theme_mgr.tokens
        folder_icon = render_icon("folder", t["accent"], 14)
        file_icon = render_icon("file", t["text_secondary"], 14)
        role = Qt.ItemDataRole.UserRole if hasattr(Qt, "ItemDataRole") else 32

        for child in node.children.values():
            item = QTreeWidgetItem([child.name])
            item.setIcon(0, folder_icon if child.is_directory else file_icon)
            item.setData(0, role, child.full_path)
            parent_item.addChild(item)
            if child.is_directory:
                item.setExpanded(True)
                self._populate_tree_children(child, item)

    def _refresh_file_list(self) -> None:
        entries = self.vfs.ls()
        self.table_files.setRowCount(len(entries))
        t = self._theme_mgr.tokens
        folder_icon = render_icon("folder", t["accent"], 14)
        file_icon = render_icon("file", t["text_secondary"], 14)

        for row, entry in enumerate(entries):
            type_str = "directory" if entry.is_directory else "file"
            name_item = QTableWidgetItem(entry.name)
            name_item.setIcon(folder_icon if entry.is_directory else file_icon)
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
        t = self._theme_mgr.tokens
        records = self.vfs.history
        self.table_history.setRowCount(len(records))

        for r, rec in enumerate(reversed(records)):
            time_item = QTableWidgetItem(rec.timestamp)
            op_item = QTableWidgetItem(rec.operation)
            path_item = QTableWidgetItem(rec.path)
            res_item = QTableWidgetItem("SUCCESS" if rec.success else "FAILED")
            res_item.setForeground(QColor(t["success"] if rec.success else t["error"]))
            msg_item = QTableWidgetItem(rec.message)

            time_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            op_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            res_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.table_history.setItem(r, 0, time_item)
            self.table_history.setItem(r, 1, op_item)
            self.table_history.setItem(r, 2, path_item)
            self.table_history.setItem(r, 3, res_item)
            self.table_history.setItem(r, 4, msg_item)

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
        raw_name = item.text().strip()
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
        raw_name = item.text().strip()
        cwd = self.vfs.pwd()
        target_path = f"{cwd}/{raw_name}".replace("//", "/")
        node = self.vfs.get_node(target_path)

        if node and node.is_directory:
            self.vfs.cd(target_path)
            self._refresh_all()
        elif node and not node.is_directory:
            self._open_file_in_editor(node)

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
            self.label_editor_title.setText(f"Editing: {self._selected_path} — Saved {len(content)} chars")
        except VFSError as e:
            QMessageBox.warning(self, "Save Error", str(e))

    def _display_stat(self, path: str) -> None:
        node = self.vfs.get_node(path)
        if not node:
            return
        meta = node.stat()
        type_str = "DIRECTORY" if node.is_directory else "FILE"
        lines = [
            f"Name:         {meta.get('name')}",
            f"Type:         {type_str}",
            f"Full Path:    {meta.get('path')}",
            f"Size:         {meta.get('size')} characters",
            f"Items Count:  {meta.get('children_count', '—')}",
            f"Created At:   {meta.get('created')}",
            f"Modified At:  {meta.get('modified')}",
        ]
        self.info_details.setText("\n".join(lines))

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
            QMessageBox.warning(self, "Rename", "Please select a file or folder first.")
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
            QMessageBox.warning(self, "Delete", "Please select a file or folder first.")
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
