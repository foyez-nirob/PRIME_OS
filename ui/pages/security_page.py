"""Protection and Security Page for PRIME OS."""

from typing import List, Optional, Dict
from core.security.models import (
    User,
    Group,
    Permission,
    ResourceType,
    SecurityResource,
    AccessResult,
    AuditEvent,
)
from core.security.security_manager import SecurityManager, SecurityValidationError
from ui.components.stat_card import StatCard
from ui.components.smooth_table import SmoothTableWidget
from ui.qt_compat import (
    Qt, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton, QFrame,
    QTableWidgetItem, QScrollArea, QSizePolicy, QComboBox, QLineEdit,
    QCheckBox, QMessageBox, QInputDialog, QColor
)


class SecurityPage(QWidget):
    """Protection and Security Page demonstrating simulated users, groups, permissions, and access control."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.sm = SecurityManager()
        self._updating_checkboxes = False
        self._setup_ui()
        self._refresh_all()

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
        self._build_session_card()
        self._build_access_tester_card()
        self._build_permission_editor_card()
        self._build_resources_card()
        self._build_users_and_groups_section()
        self._build_audit_log_card()

        self.scroll_area.setWidget(content)
        outer_layout.addWidget(self.scroll_area)

    def _build_header(self) -> None:
        header_frame = QFrame()
        header_frame.setProperty("class", "card")
        header_layout = QVBoxLayout(header_frame)
        header_layout.setContentsMargins(16, 14, 16, 14)
        header_layout.setSpacing(4)

        title = QLabel("Protection and Security Simulator")
        title.setStyleSheet("font-size: 18px; font-weight: 700; color: #0F172A;")
        desc = QLabel(
            "Simulate operating system access control, multi-user accounts, security groups, and Unix-style 9-bit permissions. "
            "Verify authorization decisions with owner, group, and others precedence rules, and inspect security audit trails in memory."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size: 13px; color: #475569;")

        header_layout.addWidget(title)
        header_layout.addWidget(desc)
        self.content_layout.addWidget(header_frame)

    def _build_stat_cards(self) -> None:
        cards_grid = QHBoxLayout()
        cards_grid.setSpacing(12)

        self.card_users = StatCard(
            title="SIMULATED USERS",
            value="3 Accounts",
            subtitle="1 Admin, 2 Standard",
            tag="Security"
        )
        self.card_groups = StatCard(
            title="SECURITY GROUPS",
            value="3 Groups",
            subtitle="admin, students, guests",
            tag="Groups"
        )
        self.card_resources = StatCard(
            title="PROTECTED OBJECTS",
            value="4 Resources",
            subtitle="Files & Documents",
            tag="Registry"
        )
        self.card_access = StatCard(
            title="LAST ACCESS CHECK",
            value="Ready",
            subtitle="Awaiting tester execution",
            tag="Audit"
        )

        cards_grid.addWidget(self.card_users)
        cards_grid.addWidget(self.card_groups)
        cards_grid.addWidget(self.card_resources)
        cards_grid.addWidget(self.card_access)
        self.content_layout.addLayout(cards_grid)

    def _build_session_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QHBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(14)

        # Current session display
        self.label_session_info = QLabel("Logged in as: student1 [Standard User]")
        self.label_session_info.setStyleSheet(
            "background: #ECFDF5; color: #065F46; border: 1px solid #A7F3D0; "
            "padding: 6px 14px; border-radius: 6px; font-weight: 700; font-size: 13px;"
        )
        layout.addWidget(self.label_session_info)
        layout.addStretch()

        layout.addWidget(QLabel("Switch Simulated User:"))
        self.combo_switch_user = QComboBox()
        self.combo_switch_user.setFixedWidth(140)
        layout.addWidget(self.combo_switch_user)

        btn_switch = QPushButton("Switch User")
        btn_switch.setStyleSheet(
            "background-color: #4F46E5; color: white; padding: 6px 14px; font-weight: 600; border-radius: 6px;"
        )
        btn_switch.clicked.connect(self._on_switch_user)
        layout.addWidget(btn_switch)

        btn_logout = QPushButton("Logout")
        btn_logout.setStyleSheet(
            "background-color: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; padding: 6px 12px; font-weight: 600; border-radius: 6px;"
        )
        btn_logout.clicked.connect(self._on_logout)
        layout.addWidget(btn_logout)

        self.content_layout.addWidget(card)

    def _build_access_tester_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        title = QLabel("Access Control & Authorization Tester")
        title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        layout.addWidget(title)

        desc = QLabel(
            "Evaluates an access request against the target resource's permission bits using standard Unix precedence: "
            "(1) Disabled accounts are denied; (2) Root/admin accounts bypass; (3) Owner bits; (4) Group bits; (5) Others bits."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #64748B; font-size: 12px;")
        layout.addWidget(desc)

        # Form controls row
        form_row = QHBoxLayout()
        form_row.setSpacing(14)

        form_row.addWidget(QLabel("User:"))
        self.combo_test_user = QComboBox()
        form_row.addWidget(self.combo_test_user, stretch=1)

        form_row.addWidget(QLabel("Resource:"))
        self.combo_test_resource = QComboBox()
        form_row.addWidget(self.combo_test_resource, stretch=2)

        form_row.addWidget(QLabel("Operation:"))
        self.combo_test_op = QComboBox()
        self.combo_test_op.addItem("Read (r)", "read")
        self.combo_test_op.addItem("Write (w)", "write")
        self.combo_test_op.addItem("Execute (x)", "execute")
        form_row.addWidget(self.combo_test_op, stretch=1)

        btn_check = QPushButton("🛡 Check Access Authorization")
        btn_check.setStyleSheet(
            "background-color: #10B981; color: white; padding: 8px 18px; font-weight: 700; border-radius: 6px; font-size: 13px;"
        )
        btn_check.clicked.connect(self._on_check_access)
        form_row.addWidget(btn_check)

        layout.addLayout(form_row)

        # Result display
        self.label_access_result = QLabel("Select parameters above and click 'Check Access Authorization' to test.")
        self.label_access_result.setWordWrap(True)
        self.label_access_result.setStyleSheet(
            "background: #F8FAFC; border: 1px solid #E2E8F0; padding: 12px 16px; border-radius: 6px; font-size: 13px; color: #334155;"
        )
        layout.addWidget(self.label_access_result)

        self.content_layout.addWidget(card)

    def _build_permission_editor_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        top_row = QHBoxLayout()
        title = QLabel("Interactive Permission Matrix Editor (chmod)")
        title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        top_row.addWidget(title)
        top_row.addStretch()

        top_row.addWidget(QLabel("Target Resource:"))
        self.combo_perm_res = QComboBox()
        self.combo_perm_res.setMinimumWidth(220)
        self.combo_perm_res.currentIndexChanged.connect(self._on_perm_resource_selected)
        top_row.addWidget(self.combo_perm_res)

        layout.addLayout(top_row)

        # 3x3 Checkbox Grid
        grid_frame = QFrame()
        grid_frame.setStyleSheet("background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px; padding: 10px;")
        grid = QGridLayout(grid_frame)
        grid.setSpacing(14)

        # Column headers
        grid.addWidget(QLabel("<b>Class</b>"), 0, 0)
        grid.addWidget(QLabel("<b>Read (r, 4)</b>"), 0, 1)
        grid.addWidget(QLabel("<b>Write (w, 2)</b>"), 0, 2)
        grid.addWidget(QLabel("<b>Execute (x, 1)</b>"), 0, 3)

        # Owner checkboxes
        grid.addWidget(QLabel("Owner (User):"), 1, 0)
        self.chk_o_r = QCheckBox()
        self.chk_o_w = QCheckBox()
        self.chk_o_x = QCheckBox()
        grid.addWidget(self.chk_o_r, 1, 1)
        grid.addWidget(self.chk_o_w, 1, 2)
        grid.addWidget(self.chk_o_x, 1, 3)

        # Group checkboxes
        grid.addWidget(QLabel("Group:"), 2, 0)
        self.chk_g_r = QCheckBox()
        self.chk_g_w = QCheckBox()
        self.chk_g_x = QCheckBox()
        grid.addWidget(self.chk_g_r, 2, 1)
        grid.addWidget(self.chk_g_w, 2, 2)
        grid.addWidget(self.chk_g_x, 2, 3)

        # Others checkboxes
        grid.addWidget(QLabel("Others (World):"), 3, 0)
        self.chk_u_r = QCheckBox()
        self.chk_u_w = QCheckBox()
        self.chk_u_x = QCheckBox()
        grid.addWidget(self.chk_u_r, 3, 1)
        grid.addWidget(self.chk_u_w, 3, 2)
        grid.addWidget(self.chk_u_x, 3, 3)

        # Connect toggled signals
        for chk in [
            self.chk_o_r, self.chk_o_w, self.chk_o_x,
            self.chk_g_r, self.chk_g_w, self.chk_g_x,
            self.chk_u_r, self.chk_u_w, self.chk_u_x
        ]:
            chk.toggled.connect(self._on_permission_checkbox_changed)

        layout.addWidget(grid_frame)

        # Bottom row: Symbolic and Numeric preview & Save button
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(14)

        self.label_perm_preview = QLabel("Symbolic: rwxr-xr--   |   Numeric (Octal): 754")
        self.label_perm_preview.setStyleSheet(
            "font-weight: 700; font-family: monospace; font-size: 13px; color: #1E293B; "
            "background: #F1F5F9; border: 1px solid #CBD5E1; padding: 6px 14px; border-radius: 6px;"
        )
        bottom_row.addWidget(self.label_perm_preview, stretch=1)

        btn_save_perms = QPushButton("💾 Apply Permissions")
        btn_save_perms.setStyleSheet(
            "background-color: #4F46E5; color: white; padding: 6px 16px; font-weight: 700; border-radius: 6px;"
        )
        btn_save_perms.clicked.connect(self._on_save_permissions)
        bottom_row.addWidget(btn_save_perms)

        layout.addLayout(bottom_row)
        self.content_layout.addWidget(card)

    def _build_resources_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        top_row = QHBoxLayout()
        title = QLabel("Protected Resources Registry")
        title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        top_row.addWidget(title)
        top_row.addStretch()

        btn_new_res = QPushButton("+ New Resource")
        btn_new_res.setStyleSheet(
            "background-color: #4F46E5; color: white; padding: 5px 12px; font-weight: 600; border-radius: 6px;"
        )
        btn_new_res.clicked.connect(self._on_create_resource)
        top_row.addWidget(btn_new_res)

        btn_chown = QPushButton("Chown (Owner)")
        btn_chown.setStyleSheet(
            "background-color: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; padding: 5px 12px; font-weight: 600; border-radius: 6px;"
        )
        btn_chown.clicked.connect(self._on_change_owner)
        top_row.addWidget(btn_chown)

        btn_chgrp = QPushButton("Chgrp (Group)")
        btn_chgrp.setStyleSheet(
            "background-color: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; padding: 5px 12px; font-weight: 600; border-radius: 6px;"
        )
        btn_chgrp.clicked.connect(self._on_change_group)
        top_row.addWidget(btn_chgrp)

        btn_del_res = QPushButton("🗑 Delete")
        btn_del_res.setStyleSheet(
            "background-color: #EF4444; color: white; padding: 5px 12px; font-weight: 600; border-radius: 6px;"
        )
        btn_del_res.clicked.connect(self._on_delete_resource)
        top_row.addWidget(btn_del_res)

        layout.addLayout(top_row)

        self.table_resources = SmoothTableWidget(0, 6)
        self.table_resources.setHorizontalHeaderLabels([
            "Resource Name", "Type", "Owner", "Owning Group", "Permissions", "Created"
        ])
        self.table_resources.cellClicked.connect(self._on_resource_row_clicked)
        self.table_resources.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        layout.addWidget(self.table_resources)

        self.content_layout.addWidget(card)

    def _build_users_and_groups_section(self) -> None:
        split_row = QHBoxLayout()
        split_row.setSpacing(14)

        # --- Users Column ---
        u_card = QFrame()
        u_card.setProperty("class", "card")
        u_layout = QVBoxLayout(u_card)
        u_layout.setContentsMargins(16, 14, 16, 14)
        u_layout.setSpacing(10)

        u_top = QHBoxLayout()
        u_title = QLabel("Simulated Users")
        u_title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        u_top.addWidget(u_title)
        u_top.addStretch()

        btn_add_u = QPushButton("+ Add User")
        btn_add_u.setStyleSheet(
            "background-color: #4F46E5; color: white; padding: 4px 10px; font-weight: 600; border-radius: 5px;"
        )
        btn_add_u.clicked.connect(self._on_create_user)
        u_top.addWidget(btn_add_u)

        btn_toggle_u = QPushButton("Toggle Active")
        btn_toggle_u.setStyleSheet(
            "background-color: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; padding: 4px 10px; font-weight: 600; border-radius: 5px;"
        )
        btn_toggle_u.clicked.connect(self._on_toggle_user_status)
        u_top.addWidget(btn_toggle_u)

        btn_del_u = QPushButton("🗑 Delete")
        btn_del_u.setStyleSheet(
            "background-color: #EF4444; color: white; padding: 4px 10px; font-weight: 600; border-radius: 5px;"
        )
        btn_del_u.clicked.connect(self._on_delete_user)
        u_top.addWidget(btn_del_u)

        u_layout.addLayout(u_top)

        self.table_users = SmoothTableWidget(0, 5)
        self.table_users.setHorizontalHeaderLabels([
            "Username", "Display Name", "Role", "Status", "Groups"
        ])
        self.table_users.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        u_layout.addWidget(self.table_users)
        split_row.addWidget(u_card, stretch=1)

        # --- Groups Column ---
        g_card = QFrame()
        g_card.setProperty("class", "card")
        g_layout = QVBoxLayout(g_card)
        g_layout.setContentsMargins(16, 14, 16, 14)
        g_layout.setSpacing(10)

        g_top = QHBoxLayout()
        g_title = QLabel("Security Groups")
        g_title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        g_top.addWidget(g_title)
        g_top.addStretch()

        btn_add_g = QPushButton("+ New Group")
        btn_add_g.setStyleSheet(
            "background-color: #0EA5E9; color: white; padding: 4px 10px; font-weight: 600; border-radius: 5px;"
        )
        btn_add_g.clicked.connect(self._on_create_group)
        g_top.addWidget(btn_add_g)

        btn_add_member = QPushButton("+ Add Member")
        btn_add_member.setStyleSheet(
            "background-color: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; padding: 4px 10px; font-weight: 600; border-radius: 5px;"
        )
        btn_add_member.clicked.connect(self._on_add_group_member)
        g_top.addWidget(btn_add_member)

        btn_del_g = QPushButton("🗑 Delete")
        btn_del_g.setStyleSheet(
            "background-color: #EF4444; color: white; padding: 4px 10px; font-weight: 600; border-radius: 5px;"
        )
        btn_del_g.clicked.connect(self._on_delete_group)
        g_top.addWidget(btn_del_g)

        g_layout.addLayout(g_top)

        self.table_groups = SmoothTableWidget(0, 3)
        self.table_groups.setHorizontalHeaderLabels([
            "Group Name", "Member Count", "Members List"
        ])
        self.table_groups.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        g_layout.addWidget(self.table_groups)
        split_row.addWidget(g_card, stretch=1)

        self.content_layout.addLayout(split_row)

    def _build_audit_log_card(self) -> None:
        card = QFrame()
        card.setProperty("class", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        top_row = QHBoxLayout()
        title = QLabel("Security Audit Log")
        title.setStyleSheet("font-size: 15px; font-weight: 600; color: #0F172A;")
        top_row.addWidget(title)
        top_row.addStretch()

        top_row.addWidget(QLabel("Filter Result:"))
        self.combo_log_filter = QComboBox()
        self.combo_log_filter.addItem("All Results", "All")
        self.combo_log_filter.addItem("SUCCESS Only", "SUCCESS")
        self.combo_log_filter.addItem("DENIED Only", "DENIED")
        self.combo_log_filter.addItem("FAILED Only", "FAILED")
        self.combo_log_filter.currentIndexChanged.connect(self._refresh_audit_log)
        top_row.addWidget(self.combo_log_filter)

        btn_refresh_log = QPushButton("↺ Refresh")
        btn_refresh_log.setStyleSheet(
            "background-color: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; padding: 5px 12px; font-weight: 600; border-radius: 6px;"
        )
        btn_refresh_log.clicked.connect(self._refresh_audit_log)
        top_row.addWidget(btn_refresh_log)

        layout.addLayout(top_row)

        self.table_audit = SmoothTableWidget(0, 6)
        self.table_audit.setHorizontalHeaderLabels([
            "Time", "Actor", "Action", "Target", "Result", "Technical Details"
        ])
        self.table_audit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        layout.addWidget(self.table_audit)

        self.content_layout.addWidget(card)

    # ------------------------------------------------------------------
    # Data Refresh & Synchronization
    # ------------------------------------------------------------------

    def _refresh_all(self) -> None:
        """Full refresh of all security tables, dropdowns, and cards."""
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
            self.label_session_info.setText(f"Logged in as: {user.username} [{role_badge} • {status_badge}]")
            self.label_session_info.setStyleSheet(
                "background: #ECFDF5; color: #065F46; border: 1px solid #A7F3D0; "
                "padding: 6px 14px; border-radius: 6px; font-weight: 700; font-size: 13px;"
                if user.is_enabled else
                "background: #FEF2F2; color: #991B1B; border: 1px solid #FECACA; "
                "padding: 6px 14px; border-radius: 6px; font-weight: 700; font-size: 13px;"
            )
        else:
            self.label_session_info.setText("Logged in as: None (Logged Out)")
            self.label_session_info.setStyleSheet(
                "background: #F1F5F9; color: #475569; border: 1px solid #CBD5E1; "
                "padding: 6px 14px; border-radius: 6px; font-weight: 700; font-size: 13px;"
            )

    def _refresh_dropdowns(self) -> None:
        users = self.sm.list_users()
        resources = self.sm.list_resources()

        # Switch user dropdown
        self.combo_switch_user.clear()
        for u in users:
            self.combo_switch_user.addItem(u.username)

        # Access tester dropdowns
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

        # Permission editor resource dropdown
        curr_perm_res = self.combo_perm_res.currentText()
        self.combo_perm_res.clear()
        for r in resources:
            self.combo_perm_res.addItem(r.name)
        if curr_perm_res:
            self.combo_perm_res.setCurrentText(curr_perm_res)
        elif resources:
            self._on_perm_resource_selected(0)

    def _refresh_users_table(self) -> None:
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

            if not u.is_enabled:
                s_item.setForeground(QColor("#EF4444"))
            else:
                s_item.setForeground(QColor("#10B981"))

            self.table_users.setItem(r, 0, u_item)
            self.table_users.setItem(r, 1, d_item)
            self.table_users.setItem(r, 2, r_item)
            self.table_users.setItem(r, 3, s_item)
            self.table_users.setItem(r, 4, g_item)

    def _refresh_groups_table(self) -> None:
        groups = self.sm.list_groups()
        self.table_groups.setRowCount(len(groups))

        # Map user_id to username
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
                res_item.setForeground(QColor("#10B981"))
            elif ev.result == "DENIED":
                res_item.setForeground(QColor("#EF4444"))
            else:
                res_item.setForeground(QColor("#F59E0B"))

            self.table_audit.setItem(r, 0, t_item)
            self.table_audit.setItem(r, 1, a_item)
            self.table_audit.setItem(r, 2, act_item)
            self.table_audit.setItem(r, 3, tgt_item)
            self.table_audit.setItem(r, 4, res_item)
            self.table_audit.setItem(r, 5, det_item)

    # ------------------------------------------------------------------
    # Permission Editor Synchronization
    # ------------------------------------------------------------------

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
            f"Symbolic: {p.to_symbolic()}   |   Numeric (Octal): {p.to_numeric()}"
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
                f"Saved: {new_p.to_symbolic()} ({new_p.to_numeric()}) for '{res_name}' (OK)"
            )
        except SecurityValidationError as e:
            QMessageBox.warning(self, "Permission Error", str(e))

    def _on_resource_row_clicked(self, row: int, col: int) -> None:
        item = self.table_resources.item(row, 0)
        if item:
            self.combo_perm_res.setCurrentText(item.text())

    # ------------------------------------------------------------------
    # Access Control Tester Execution
    # ------------------------------------------------------------------

    def _on_check_access(self) -> None:
        username = self.combo_test_user.currentText()
        res_name = self.combo_test_resource.currentText()
        op = self.combo_test_op.currentData()

        if not username or not res_name or not op:
            return

        result: AccessResult = self.sm.check_access(username, res_name, op)

        if result.allowed:
            self.label_access_result.setText(
                f"✅ ACCESS GRANTED\n"
                f"User: {result.user}  |  Resource: {result.resource}  |  Requested Operation: {result.requested_op.upper()}\n"
                f"Class Evaluated: {result.permission_class.upper()}  |  Active Bits: {result.permission_bits}\n"
                f"Explanation: {result.explanation}"
            )
            self.label_access_result.setStyleSheet(
                "background-color: #ECFDF5; color: #065F46; border: 1px solid #A7F3D0; "
                "padding: 12px 16px; border-radius: 6px; font-weight: 600; font-size: 13px;"
            )
            self.card_access.set_value(f"{result.requested_op.upper()} Granted")
            self.card_access.set_subtitle(f"{result.user} -> {result.resource}")
        else:
            self.label_access_result.setText(
                f"❌ ACCESS DENIED\n"
                f"User: {result.user}  |  Resource: {result.resource}  |  Requested Operation: {result.requested_op.upper()}\n"
                f"Class Evaluated: {result.permission_class.upper()}  |  Active Bits: {result.permission_bits}\n"
                f"Explanation: {result.explanation}"
            )
            self.label_access_result.setStyleSheet(
                "background-color: #FEF2F2; color: #991B1B; border: 1px solid #FECACA; "
                "padding: 12px 16px; border-radius: 6px; font-weight: 600; font-size: 13px;"
            )
            self.card_access.set_value(f"{result.requested_op.upper()} Denied")
            self.card_access.set_subtitle(f"{result.user} -> {result.resource}")

        self._refresh_audit_log()

    # ------------------------------------------------------------------
    # User Actions
    # ------------------------------------------------------------------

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

    # ------------------------------------------------------------------
    # Group Actions
    # ------------------------------------------------------------------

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

    # ------------------------------------------------------------------
    # Resource Actions
    # ------------------------------------------------------------------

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
