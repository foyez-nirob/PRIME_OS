"""Protection and Security Page for PRIME OS."""

from typing import Optional
from core.security.models import (
    Permission,
    ResourceType,
    AccessResult,
)
from core.security.security_manager import SecurityManager, SecurityValidationError
from ui.components.stat_card import StatCard
from ui.components.telemetry_strip import TelemetryStrip
from ui.components.smooth_table import SmoothTableWidget
from ui.components.icons import render_icon
from ui.themes.theme_manager import ThemeManager, get_mono_font
from ui.qt_compat import (
    Qt, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QFrame, QTableWidgetItem, QHeaderView, QScrollArea, QSplitter, QTabWidget,
    QSizePolicy, QComboBox, QCheckBox, QMessageBox, QInputDialog, QColor, QSize
)


def _polish(widget: QWidget) -> None:
    if hasattr(widget, "style") and widget.style() is not None:
        widget.style().unpolish(widget)
        widget.style().polish(widget)


class SecurityPage(QWidget):
    """Protection and Security Page (Session Strip + 3-Tab Segmented Workbench)."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.sm = SecurityManager()
        self._updating_checkboxes = False
        self._theme_mgr = ThemeManager.get_instance()
        self._setup_ui()
        self._theme_mgr.theme_changed.connect(self._on_theme_changed)
        self._refresh_all()

    def _on_theme_changed(self, *_args: object) -> None:
        self._sync_theme_icons()
        self._refresh_users_table()
        self._refresh_audit_log()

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
        self._build_session_card()

        # Segmented Tabs (All widgets instantiated eagerly for instant access)
        self.tabs = QTabWidget()
        self.tabs.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        self.tabs.addTab(self._build_access_tab(), "Access & Permissions")
        self.tabs.addTab(self._build_directory_tab(), "Users & Groups")
        self.tabs.addTab(self._build_audit_tab(), "Audit Trail")
        self.content_layout.addWidget(self.tabs, stretch=1)

        self.scroll_area.setWidget(content)
        outer_layout.addWidget(self.scroll_area)
        self._sync_theme_icons()

    def _build_stat_cards(self) -> None:
        self.card_users = StatCard(title="Users", value="3 Accounts", subtitle="1 Admin, 2 Standard")
        self.card_groups = StatCard(title="Groups", value="3 Groups", subtitle="admin, students, guests")
        self.card_resources = StatCard(title="Objects", value="4 Resources", subtitle="Protected files")
        self.card_access = StatCard(title="Last Check", value="Ready", subtitle="Awaiting test")

        strip = TelemetryStrip([
            self.card_users,
            self.card_groups,
            self.card_resources,
            self.card_access,
        ])
        self.content_layout.addWidget(strip)

    def _build_session_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "content_card")
        layout = QHBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(12)

        self.label_session_info = QLabel("Logged in as: student1 [Standard User]")
        self.label_session_info.setProperty("class", "status_banner")
        self.label_session_info.setProperty("status", "safe")
        self.label_session_info.setFont(get_mono_font(11, bold=True))
        layout.addWidget(self.label_session_info)
        layout.addStretch()

        lbl_sw = QLabel("Switch User")
        lbl_sw.setProperty("class", "field_label")
        layout.addWidget(lbl_sw)

        self.combo_switch_user = QComboBox()
        self.combo_switch_user.setFixedWidth(136)
        layout.addWidget(self.combo_switch_user)

        btn_switch = QPushButton("Switch User")
        btn_switch.setProperty("class", "btn_primary")
        btn_switch.clicked.connect(self._on_switch_user)
        layout.addWidget(btn_switch)

        btn_logout = QPushButton("Logout")
        btn_logout.setProperty("class", "btn_secondary")
        btn_logout.clicked.connect(self._on_logout)
        layout.addWidget(btn_logout)

        self.content_layout.addWidget(card)

    def _build_access_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(14)

        top_split = QSplitter(Qt.Orientation.Horizontal)
        top_split.setChildrenCollapsible(False)

        # Left (52%): Access Control Tester
        tester_card = QFrame()
        tester_card.setProperty("class", "content_card")
        tester_card.setMinimumWidth(330)
        t_layout = QVBoxLayout(tester_card)
        t_layout.setContentsMargins(16, 14, 16, 14)
        t_layout.setSpacing(10)

        t_title = QLabel("Access Control & Authorization Tester")
        t_title.setProperty("class", "section_title")
        t_layout.addWidget(t_title)

        t_desc = QLabel(
            "Precedence: (1) Disabled account denied -> (2) Root/Admin bypass -> (3) Owner bits -> (4) Group bits -> (5) Others bits."
        )
        t_desc.setProperty("class", "muted_text")
        t_desc.setWordWrap(True)
        t_layout.addWidget(t_desc)

        form_grid = QGridLayout()
        form_grid.setSpacing(8)

        lbl_u = QLabel("User")
        lbl_u.setProperty("class", "field_label")
        form_grid.addWidget(lbl_u, 0, 0)
        self.combo_test_user = QComboBox()
        form_grid.addWidget(self.combo_test_user, 0, 1)

        lbl_r = QLabel("Resource")
        lbl_r.setProperty("class", "field_label")
        form_grid.addWidget(lbl_r, 1, 0)
        self.combo_test_resource = QComboBox()
        form_grid.addWidget(self.combo_test_resource, 1, 1)

        lbl_op = QLabel("Operation")
        lbl_op.setProperty("class", "field_label")
        form_grid.addWidget(lbl_op, 2, 0)
        self.combo_test_op = QComboBox()
        self.combo_test_op.addItem("Read (r)", "read")
        self.combo_test_op.addItem("Write (w)", "write")
        self.combo_test_op.addItem("Execute (x)", "execute")
        form_grid.addWidget(self.combo_test_op, 2, 1)

        form_grid.setColumnStretch(1, 1)
        t_layout.addLayout(form_grid)

        self.btn_check_access = QPushButton("Check Access Authorization")
        self.btn_check_access.setProperty("class", "btn_primary")
        self.btn_check_access.setIconSize(QSize(14, 14))
        self.btn_check_access.clicked.connect(self._on_check_access)
        t_layout.addWidget(self.btn_check_access)

        self.label_access_result = QLabel("Select parameters above and click 'Check Access Authorization'.")
        self.label_access_result.setProperty("class", "status_banner")
        self.label_access_result.setProperty("status", "")
        self.label_access_result.setWordWrap(True)
        t_layout.addWidget(self.label_access_result)
        t_layout.addStretch()

        top_split.addWidget(tester_card)

        # Right (48%): 3x3 Unix Permission Matrix (chmod)
        perm_card = QFrame()
        perm_card.setProperty("class", "content_card")
        perm_card.setMinimumWidth(300)
        p_layout = QVBoxLayout(perm_card)
        p_layout.setContentsMargins(16, 14, 16, 14)
        p_layout.setSpacing(10)

        perm_top = QHBoxLayout()
        p_title = QLabel("Permission Matrix (chmod)")
        p_title.setProperty("class", "section_title")
        perm_top.addWidget(p_title)
        perm_top.addStretch()

        self.combo_perm_res = QComboBox()
        self.combo_perm_res.setMinimumWidth(160)
        self.combo_perm_res.currentIndexChanged.connect(self._on_perm_resource_selected)
        perm_top.addWidget(self.combo_perm_res)
        p_layout.addLayout(perm_top)

        grid_frame = QFrame()
        grid_frame.setProperty("class", "inset_well")
        grid = QGridLayout(grid_frame)
        grid.setContentsMargins(12, 10, 12, 10)
        grid.setSpacing(10)

        for col, text in enumerate(("Scope", "Read (4)", "Write (2)", "Exec (1)")):
            hdr = QLabel(text)
            hdr.setProperty("class", "field_label")
            grid.addWidget(hdr, 0, col)

        grid.addWidget(QLabel("Owner"), 1, 0)
        self.chk_o_r = QCheckBox()
        self.chk_o_w = QCheckBox()
        self.chk_o_x = QCheckBox()
        grid.addWidget(self.chk_o_r, 1, 1)
        grid.addWidget(self.chk_o_w, 1, 2)
        grid.addWidget(self.chk_o_x, 1, 3)

        grid.addWidget(QLabel("Group"), 2, 0)
        self.chk_g_r = QCheckBox()
        self.chk_g_w = QCheckBox()
        self.chk_g_x = QCheckBox()
        grid.addWidget(self.chk_g_r, 2, 1)
        grid.addWidget(self.chk_g_w, 2, 2)
        grid.addWidget(self.chk_g_x, 2, 3)

        grid.addWidget(QLabel("Others"), 3, 0)
        self.chk_u_r = QCheckBox()
        self.chk_u_w = QCheckBox()
        self.chk_u_x = QCheckBox()
        grid.addWidget(self.chk_u_r, 3, 1)
        grid.addWidget(self.chk_u_w, 3, 2)
        grid.addWidget(self.chk_u_x, 3, 3)

        for chk in [
            self.chk_o_r, self.chk_o_w, self.chk_o_x,
            self.chk_g_r, self.chk_g_w, self.chk_g_x,
            self.chk_u_r, self.chk_u_w, self.chk_u_x
        ]:
            chk.toggled.connect(self._on_permission_checkbox_changed)

        p_layout.addWidget(grid_frame)

        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(10)
        self.label_perm_preview = QLabel("Symbolic: rwxr-xr-- | Octal: 754")
        self.label_perm_preview.setProperty("class", "mono_well")
        bottom_row.addWidget(self.label_perm_preview, stretch=1)

        self.btn_save_perms = QPushButton("Apply Permissions")
        self.btn_save_perms.setProperty("class", "btn_primary")
        self.btn_save_perms.setIconSize(QSize(14, 14))
        self.btn_save_perms.clicked.connect(self._on_save_permissions)
        bottom_row.addWidget(self.btn_save_perms)
        p_layout.addLayout(bottom_row)
        p_layout.addStretch()

        top_split.addWidget(perm_card)
        top_split.setStretchFactor(0, 52)
        top_split.setStretchFactor(1, 48)
        layout.addWidget(top_split)

        # Bottom: Protected Resources Registry
        res_card = QFrame()
        res_card.setProperty("class", "content_card")
        r_layout = QVBoxLayout(res_card)
        r_layout.setContentsMargins(16, 12, 16, 14)
        r_layout.setSpacing(10)

        r_top = QHBoxLayout()
        r_title = QLabel("Protected Resources Registry")
        r_title.setProperty("class", "section_title")
        r_top.addWidget(r_title)
        r_top.addStretch()

        btn_new_res = QPushButton("+ New Resource")
        btn_new_res.setProperty("class", "btn_primary")
        btn_new_res.clicked.connect(self._on_create_resource)
        r_top.addWidget(btn_new_res)

        btn_chown = QPushButton("Chown")
        btn_chown.setProperty("class", "btn_secondary")
        btn_chown.clicked.connect(self._on_change_owner)
        r_top.addWidget(btn_chown)

        btn_chgrp = QPushButton("Chgrp")
        btn_chgrp.setProperty("class", "btn_secondary")
        btn_chgrp.clicked.connect(self._on_change_group)
        r_top.addWidget(btn_chgrp)

        btn_del_res = QPushButton("Delete")
        btn_del_res.setProperty("class", "btn_danger")
        btn_del_res.clicked.connect(self._on_delete_resource)
        r_top.addWidget(btn_del_res)
        r_layout.addLayout(r_top)

        self.table_resources = SmoothTableWidget(0, 6)
        self.table_resources.setHorizontalHeaderLabels([
            "Resource Path / Name", "Type", "Owner", "Group", "Mode", "Created"
        ])
        self.table_resources.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 6):
            self.table_resources.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.table_resources.verticalHeader().setVisible(False)
        self.table_resources.cellClicked.connect(self._on_resource_row_clicked)
        self.table_resources.setMinimumHeight(175)
        self.table_resources.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        r_layout.addWidget(self.table_resources)

        layout.addWidget(res_card)
        return tab

    def _build_directory_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        # Users Column (56%)
        u_card = QFrame()
        u_card.setProperty("class", "content_card")
        u_card.setMinimumWidth(330)
        u_layout = QVBoxLayout(u_card)
        u_layout.setContentsMargins(14, 12, 14, 14)
        u_layout.setSpacing(10)

        u_top = QHBoxLayout()
        u_title = QLabel("Simulated Users")
        u_title.setProperty("class", "section_title")
        u_top.addWidget(u_title)
        u_top.addStretch()

        btn_add_u = QPushButton("+ Add User")
        btn_add_u.setProperty("class", "btn_primary")
        btn_add_u.clicked.connect(self._on_create_user)
        u_top.addWidget(btn_add_u)

        btn_toggle_u = QPushButton("Toggle Active")
        btn_toggle_u.setProperty("class", "btn_secondary")
        btn_toggle_u.clicked.connect(self._on_toggle_user_status)
        u_top.addWidget(btn_toggle_u)

        btn_del_u = QPushButton("Delete")
        btn_del_u.setProperty("class", "btn_danger")
        btn_del_u.clicked.connect(self._on_delete_user)
        u_top.addWidget(btn_del_u)
        u_layout.addLayout(u_top)

        self.table_users = SmoothTableWidget(0, 5)
        self.table_users.setHorizontalHeaderLabels([
            "Username", "Display Name", "Role", "Status", "Groups"
        ])
        for col in (0, 2, 3):
            self.table_users.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        for col in (1, 4):
            self.table_users.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.Stretch)
        self.table_users.verticalHeader().setVisible(False)
        self.table_users.setMinimumHeight(260)
        self.table_users.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        u_layout.addWidget(self.table_users)
        splitter.addWidget(u_card)

        # Groups Column (44%)
        g_card = QFrame()
        g_card.setProperty("class", "content_card")
        g_card.setMinimumWidth(260)
        g_layout = QVBoxLayout(g_card)
        g_layout.setContentsMargins(14, 12, 14, 14)
        g_layout.setSpacing(10)

        g_top = QHBoxLayout()
        g_title = QLabel("Security Groups")
        g_title.setProperty("class", "section_title")
        g_top.addWidget(g_title)
        g_top.addStretch()

        btn_add_g = QPushButton("+ New Group")
        btn_add_g.setProperty("class", "btn_primary")
        btn_add_g.clicked.connect(self._on_create_group)
        g_top.addWidget(btn_add_g)

        btn_add_member = QPushButton("+ Member")
        btn_add_member.setProperty("class", "btn_secondary")
        btn_add_member.clicked.connect(self._on_add_group_member)
        g_top.addWidget(btn_add_member)

        btn_del_g = QPushButton("Delete")
        btn_del_g.setProperty("class", "btn_danger")
        btn_del_g.clicked.connect(self._on_delete_group)
        g_top.addWidget(btn_del_g)
        g_layout.addLayout(g_top)

        self.table_groups = SmoothTableWidget(0, 3)
        self.table_groups.setHorizontalHeaderLabels([
            "Group", "Members", "Member List"
        ])
        self.table_groups.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table_groups.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table_groups.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table_groups.verticalHeader().setVisible(False)
        self.table_groups.setMinimumHeight(260)
        self.table_groups.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        g_layout.addWidget(self.table_groups)
        splitter.addWidget(g_card)

        splitter.setStretchFactor(0, 56)
        splitter.setStretchFactor(1, 44)
        layout.addWidget(splitter)
        return tab

    def _build_audit_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(14, 14, 14, 14)

        card = QFrame()
        card.setProperty("class", "content_card")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(16, 12, 16, 14)
        c_layout.setSpacing(10)

        top_row = QHBoxLayout()
        title = QLabel("Security Audit Log")
        title.setProperty("class", "section_title")
        top_row.addWidget(title)
        top_row.addStretch()

        lbl_f = QLabel("Filter Result")
        lbl_f.setProperty("class", "field_label")
        top_row.addWidget(lbl_f)

        self.combo_log_filter = QComboBox()
        self.combo_log_filter.addItem("All Results", "All")
        self.combo_log_filter.addItem("SUCCESS Only", "SUCCESS")
        self.combo_log_filter.addItem("DENIED Only", "DENIED")
        self.combo_log_filter.addItem("FAILED Only", "FAILED")
        self.combo_log_filter.currentIndexChanged.connect(self._refresh_audit_log)
        top_row.addWidget(self.combo_log_filter)

        self.btn_refresh_log = QPushButton("Refresh")
        self.btn_refresh_log.setProperty("class", "btn_ghost")
        self.btn_refresh_log.setIconSize(QSize(14, 14))
        self.btn_refresh_log.clicked.connect(self._refresh_audit_log)
        top_row.addWidget(self.btn_refresh_log)
        c_layout.addLayout(top_row)

        self.table_audit = SmoothTableWidget(0, 6)
        self.table_audit.setHorizontalHeaderLabels([
            "Time", "Actor", "Action", "Target", "Result", "Details"
        ])
        for col in (0, 1, 2, 4):
            self.table_audit.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        for col in (3, 5):
            self.table_audit.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.Stretch)
        self.table_audit.verticalHeader().setVisible(False)
        self.table_audit.setMinimumHeight(280)
        self.table_audit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        c_layout.addWidget(self.table_audit)

        layout.addWidget(card)
        return tab

    def _sync_theme_icons(self, *_args: object) -> None:
        t = self._theme_mgr.tokens
        self.btn_check_access.setIcon(render_icon("security", t["surface"], 14))
        self.btn_save_perms.setIcon(render_icon("check", t["surface"], 14))
        self.btn_refresh_log.setIcon(render_icon("reset", t["text_secondary"], 14))

    def refresh(self) -> None:
        """Refresh view when navigated to."""
        self._refresh_all()

    def _refresh_all(self) -> None:
        self._refresh_stat_cards()
        self._refresh_session_ui()
        self._refresh_dropdowns()
        self._refresh_users_table()
        self._refresh_groups_table()
        self._refresh_resources_table()
        self._refresh_audit_log()

    def _refresh_stat_cards(self) -> None:
        users = self.sm.list_users()
        active_u = sum(1 for u in users if u.is_enabled)
        groups = self.sm.list_groups()
        resources = self.sm.list_resources()

        self.card_users.set_value(f"{len(users)} Accounts")
        self.card_users.set_subtitle(f"{active_u} active, {len(users) - active_u} disabled")

        self.card_groups.set_value(f"{len(groups)} Groups")
        self.card_groups.set_subtitle(", ".join(g.name for g in groups[:3]))

        self.card_resources.set_value(f"{len(resources)} Objects")
        self.card_resources.set_subtitle("Files & Documents")

    def _refresh_session_ui(self) -> None:
        user = self.sm.current_user
        if user:
            role_badge = "Administrator" if user.is_admin else "Standard User"
            status_badge = "Active" if user.is_enabled else "Disabled"
            self.label_session_info.setText(f"Logged in as: {user.username} [{role_badge} · {status_badge}]")
            self.label_session_info.setProperty("status", "safe" if user.is_enabled else "error")
        else:
            self.label_session_info.setText("Logged in as: None (Logged Out)")
            self.label_session_info.setProperty("status", "")
        _polish(self.label_session_info)

    def _refresh_dropdowns(self) -> None:
        users = self.sm.list_users()
        resources = self.sm.list_resources()

        self.combo_switch_user.clear()
        for u in users:
            self.combo_switch_user.addItem(u.username)

        curr_test_user = self.combo_test_user.currentText()
        curr_test_res = self.combo_test_resource.currentText()

        self.combo_test_user.clear()
        for u in users:
            self.combo_test_user.addItem(u.username)
        if curr_test_user:
            self.combo_test_user.setCurrentText(curr_test_user)

        self.combo_test_resource.clear()
        for r in resources:
            self.combo_test_resource.addItem(r.name)
        if curr_test_res:
            self.combo_test_resource.setCurrentText(curr_test_res)

        curr_perm_res = self.combo_perm_res.currentText()
        self.combo_perm_res.clear()
        for r in resources:
            self.combo_perm_res.addItem(r.name)
        if curr_perm_res:
            self.combo_perm_res.setCurrentText(curr_perm_res)
        elif resources:
            self._on_perm_resource_selected(0)

    def _refresh_users_table(self) -> None:
        t = self._theme_mgr.tokens
        users = self.sm.list_users()
        self.table_users.setRowCount(len(users))

        for r, u in enumerate(users):
            grp_names = self.sm.get_user_group_names(u.username)
            role_str = "Admin (root)" if u.is_admin else "Standard"
            status_str = "ENABLED" if u.is_enabled else "DISABLED"

            u_item = QTableWidgetItem(u.username)
            d_item = QTableWidgetItem(u.display_name)
            r_item = QTableWidgetItem(role_str)
            s_item = QTableWidgetItem(status_str)
            g_item = QTableWidgetItem(", ".join(grp_names) if grp_names else "—")

            r_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            s_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            s_item.setForeground(QColor(t["success"] if u.is_enabled else t["error"]))

            self.table_users.setItem(r, 0, u_item)
            self.table_users.setItem(r, 1, d_item)
            self.table_users.setItem(r, 2, r_item)
            self.table_users.setItem(r, 3, s_item)
            self.table_users.setItem(r, 4, g_item)

    def _refresh_groups_table(self) -> None:
        groups = self.sm.list_groups()
        self.table_groups.setRowCount(len(groups))
        id_to_user = {u.user_id: u.username for u in self.sm.list_users()}

        for r, g in enumerate(groups):
            members = [id_to_user.get(uid, uid) for uid in g.member_user_ids]
            name_item = QTableWidgetItem(g.name)
            cnt_item = QTableWidgetItem(str(len(members)))
            mem_item = QTableWidgetItem(", ".join(members) if members else "(empty)")
            cnt_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.table_groups.setItem(r, 0, name_item)
            self.table_groups.setItem(r, 1, cnt_item)
            self.table_groups.setItem(r, 2, mem_item)

    def _refresh_resources_table(self) -> None:
        resources = self.sm.list_resources()
        self.table_resources.setRowCount(len(resources))

        for r, res in enumerate(resources):
            n_item = QTableWidgetItem(res.name)
            t_item = QTableWidgetItem(res.resource_type.value.upper())
            o_item = QTableWidgetItem(res.owner_username)
            g_item = QTableWidgetItem(res.owning_group_name)
            p_item = QTableWidgetItem(f"{res.permissions.to_symbolic()} ({res.permissions.to_numeric()})")
            c_item = QTableWidgetItem(res.created_at.strftime("%H:%M:%S"))

            t_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            o_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            g_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            p_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            c_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.table_resources.setItem(r, 0, n_item)
            self.table_resources.setItem(r, 1, t_item)
            self.table_resources.setItem(r, 2, o_item)
            self.table_resources.setItem(r, 3, g_item)
            self.table_resources.setItem(r, 4, p_item)
            self.table_resources.setItem(r, 5, c_item)

    def _refresh_audit_log(self) -> None:
        t = self._theme_mgr.tokens
        filt = self.combo_log_filter.currentData() if hasattr(self, "combo_log_filter") else "All"
        events = self.sm.filter_audit_log(result=filt)
        self.table_audit.setRowCount(len(events))

        for r, ev in enumerate(reversed(events)):
            t_item = QTableWidgetItem(ev.timestamp)
            a_item = QTableWidgetItem(ev.actor)
            act_item = QTableWidgetItem(ev.action)
            tgt_item = QTableWidgetItem(ev.target)
            res_item = QTableWidgetItem(ev.result)
            det_item = QTableWidgetItem(ev.details)

            t_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            a_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            res_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            if ev.result == "SUCCESS":
                res_item.setForeground(QColor(t["success"]))
            elif ev.result == "DENIED":
                res_item.setForeground(QColor(t["error"]))
            else:
                res_item.setForeground(QColor(t["warning"]))

            self.table_audit.setItem(r, 0, t_item)
            self.table_audit.setItem(r, 1, a_item)
            self.table_audit.setItem(r, 2, act_item)
            self.table_audit.setItem(r, 3, tgt_item)
            self.table_audit.setItem(r, 4, res_item)
            self.table_audit.setItem(r, 5, det_item)

    def _on_perm_resource_selected(self, index: int) -> None:
        res_name = self.combo_perm_res.currentText()
        res = self.sm.get_resource(res_name)
        if not res:
            return

        self._updating_checkboxes = True
        p = res.permissions

        self.chk_o_r.setChecked(p.owner_read)
        self.chk_o_w.setChecked(p.owner_write)
        self.chk_o_x.setChecked(p.owner_execute)

        self.chk_g_r.setChecked(p.group_read)
        self.chk_g_w.setChecked(p.group_write)
        self.chk_g_x.setChecked(p.group_execute)

        self.chk_u_r.setChecked(p.others_read)
        self.chk_u_w.setChecked(p.others_write)
        self.chk_u_x.setChecked(p.others_execute)

        self._updating_checkboxes = False
        self._update_perm_preview_label()

    def _on_permission_checkbox_changed(self) -> None:
        if self._updating_checkboxes:
            return
        self._update_perm_preview_label()

    def _get_current_editor_permission(self) -> Permission:
        return Permission(
            owner_read=self.chk_o_r.isChecked(),
            owner_write=self.chk_o_w.isChecked(),
            owner_execute=self.chk_o_x.isChecked(),
            group_read=self.chk_g_r.isChecked(),
            group_write=self.chk_g_w.isChecked(),
            group_execute=self.chk_g_x.isChecked(),
            others_read=self.chk_u_r.isChecked(),
            others_write=self.chk_u_w.isChecked(),
            others_execute=self.chk_u_x.isChecked(),
        )

    def _update_perm_preview_label(self) -> None:
        p = self._get_current_editor_permission()
        self.label_perm_preview.setText(
            f"Symbolic: {p.to_symbolic()}   |   Octal: {p.to_numeric()}"
        )

    def _on_save_permissions(self) -> None:
        res_name = self.combo_perm_res.currentText()
        if not res_name:
            return
        new_p = self._get_current_editor_permission()
        try:
            self.sm.update_resource_permissions(res_name, new_p)
            self._refresh_all()
            self.label_perm_preview.setText(
                f"Saved: {new_p.to_symbolic()} ({new_p.to_numeric()}) for '{res_name}'"
            )
        except SecurityValidationError as e:
            QMessageBox.warning(self, "Permission Error", str(e))

    def _on_resource_row_clicked(self, row: int, col: int) -> None:
        item = self.table_resources.item(row, 0)
        if item:
            self.combo_perm_res.setCurrentText(item.text())

    def _on_check_access(self) -> None:
        username = self.combo_test_user.currentText()
        res_name = self.combo_test_resource.currentText()
        op = self.combo_test_op.currentData()

        if not username or not res_name or not op:
            return

        result: AccessResult = self.sm.check_access(username, res_name, op)

        if result.allowed:
            self.label_access_result.setText(
                f"ACCESS GRANTED\n"
                f"User: {result.user}  |  Resource: {result.resource}  |  Operation: {result.requested_op.upper()}\n"
                f"Precedence: {result.permission_class.upper()}  |  Active Bits: {result.permission_bits}\n"
                f"Explanation: {result.explanation}"
            )
            self.label_access_result.setProperty("status", "granted")
            self.card_access.set_value(f"{result.requested_op.upper()} Granted")
            self.card_access.set_subtitle(f"{result.user} -> {result.resource}")
        else:
            self.label_access_result.setText(
                f"ACCESS DENIED\n"
                f"User: {result.user}  |  Resource: {result.resource}  |  Operation: {result.requested_op.upper()}\n"
                f"Precedence: {result.permission_class.upper()}  |  Active Bits: {result.permission_bits}\n"
                f"Explanation: {result.explanation}"
            )
            self.label_access_result.setProperty("status", "denied")
            self.card_access.set_value(f"{result.requested_op.upper()} Denied")
            self.card_access.set_subtitle(f"{result.user} -> {result.resource}")

        _polish(self.label_access_result)
        self._refresh_audit_log()

    def _on_switch_user(self) -> None:
        target = self.combo_switch_user.currentText()
        if target:
            self.sm.switch_user(target)
            self._refresh_session_ui()
            self._refresh_audit_log()

    def _on_logout(self) -> None:
        self.sm.logout()
        self._refresh_session_ui()
        self._refresh_audit_log()

    def _on_create_user(self) -> None:
        username, ok = QInputDialog.getText(self, "Create User", "Enter unique username (alphanumeric, 3-20 chars):")
        if not ok or not username.strip():
            return
        disp_name, ok2 = QInputDialog.getText(self, "Display Name", f"Enter display name for '{username}':")
        if not ok2:
            return
        try:
            self.sm.create_user(username.strip(), disp_name.strip() or username.strip())
            self._refresh_all()
        except SecurityValidationError as e:
            QMessageBox.warning(self, "User Creation Error", str(e))

    def _on_toggle_user_status(self) -> None:
        r = self.table_users.currentRow()
        if r < 0:
            QMessageBox.information(self, "Select User", "Please select a user in the table first.")
            return
        username = self.table_users.item(r, 0).text()
        try:
            self.sm.toggle_user_status(username)
            self._refresh_all()
        except SecurityValidationError as e:
            QMessageBox.warning(self, "Status Error", str(e))

    def _on_delete_user(self) -> None:
        r = self.table_users.currentRow()
        if r < 0:
            QMessageBox.information(self, "Select User", "Please select a user in the table first.")
            return
        username = self.table_users.item(r, 0).text()
        reply = QMessageBox.question(
            self, "Confirm Delete User",
            f"Are you sure you want to delete user account '{username}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            self.sm.delete_user(username)
            self._refresh_all()
        except SecurityValidationError as e:
            QMessageBox.warning(self, "Delete Error", str(e))

    def _on_create_group(self) -> None:
        name, ok = QInputDialog.getText(self, "Create Group", "Enter group name (2-20 chars):")
        if not ok or not name.strip():
            return
        try:
            self.sm.create_group(name.strip())
            self._refresh_all()
        except SecurityValidationError as e:
            QMessageBox.warning(self, "Group Creation Error", str(e))

    def _on_add_group_member(self) -> None:
        r = self.table_groups.currentRow()
        if r < 0:
            QMessageBox.information(self, "Select Group", "Please select a group in the table first.")
            return
        group_name = self.table_groups.item(r, 0).text()
        username, ok = QInputDialog.getText(self, "Add Member", f"Enter username to add to group '{group_name}':")
        if not ok or not username.strip():
            return
        try:
            self.sm.add_user_to_group(username.strip(), group_name)
            self._refresh_all()
        except SecurityValidationError as e:
            QMessageBox.warning(self, "Membership Error", str(e))

    def _on_delete_group(self) -> None:
        r = self.table_groups.currentRow()
        if r < 0:
            QMessageBox.information(self, "Select Group", "Please select a group in the table first.")
            return
        group_name = self.table_groups.item(r, 0).text()
        reply = QMessageBox.question(
            self, "Confirm Delete Group",
            f"Are you sure you want to delete group '{group_name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            self.sm.delete_group(group_name)
            self._refresh_all()
        except SecurityValidationError as e:
            QMessageBox.warning(self, "Delete Group Error", str(e))

    def _on_create_resource(self) -> None:
        name, ok = QInputDialog.getText(self, "New Resource", "Enter resource identifier/path:")
        if not ok or not name.strip():
            return
        curr_user = self.sm.current_username
        if curr_user == "SYSTEM":
            curr_user = "root"

        try:
            self.sm.create_resource(
                name=name.strip(),
                resource_type=ResourceType.FILE,
                owner_username=curr_user,
                owning_group_name="students" if curr_user != "root" else "admin",
                permissions=Permission.from_numeric("644")
            )
            self._refresh_all()
            self.combo_perm_res.setCurrentText(name.strip())
        except SecurityValidationError as e:
            QMessageBox.warning(self, "Resource Error", str(e))

    def _on_change_owner(self) -> None:
        r = self.table_resources.currentRow()
        if r < 0:
            QMessageBox.information(self, "Select Resource", "Please select a resource in the table first.")
            return
        res_name = self.table_resources.item(r, 0).text()
        new_owner, ok = QInputDialog.getText(self, "Change Owner", f"Enter new owner for '{res_name}':")
        if not ok or not new_owner.strip():
            return
        try:
            self.sm.change_resource_owner(res_name, new_owner.strip())
            self._refresh_all()
        except SecurityValidationError as e:
            QMessageBox.warning(self, "Chown Error", str(e))

    def _on_change_group(self) -> None:
        r = self.table_resources.currentRow()
        if r < 0:
            QMessageBox.information(self, "Select Resource", "Please select a resource in the table first.")
            return
        res_name = self.table_resources.item(r, 0).text()
        new_group, ok = QInputDialog.getText(self, "Change Group", f"Enter new owning group for '{res_name}':")
        if not ok or not new_group.strip():
            return
        try:
            self.sm.change_resource_group(res_name, new_group.strip())
            self._refresh_all()
        except SecurityValidationError as e:
            QMessageBox.warning(self, "Chgrp Error", str(e))

    def _on_delete_resource(self) -> None:
        r = self.table_resources.currentRow()
        if r < 0:
            QMessageBox.information(self, "Select Resource", "Please select a resource in the table first.")
            return
        res_name = self.table_resources.item(r, 0).text()
        reply = QMessageBox.question(
            self, "Confirm Delete Resource",
            f"Are you sure you want to delete resource '{res_name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            self.sm.delete_resource(res_name)
            self._refresh_all()
        except SecurityValidationError as e:
            QMessageBox.warning(self, "Delete Resource Error", str(e))
