#!/usr/bin/env python3

import sys
import sqlite3

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QLineEdit,
    QPlainTextEdit,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QSplitter,
    QInputDialog,
    QMessageBox,
    QAbstractItemView,
)

from archon_database import ArchonDatabase
from archon_commands import CommandController


# ==================================================
# CONFIGURATION
# ==================================================

APP_NAME = "BlueCore Archon"
VERSION = "1.1.0"
MILESTONE = "M008-A"

WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 700
MIN_WIDTH = 800
MIN_HEIGHT = 550

SIDEBAR_WIDTH = 260
OUTPUT_HEIGHT = 300

COLOR_BACKGROUND = "#0b111b"
COLOR_PANEL = "#111b29"
COLOR_INPUT = "#0d1622"
COLOR_BORDER = "#25374c"
COLOR_ACCENT = "#299cf0"
COLOR_TEXT = "#dbe7f5"
COLOR_MUTED = "#8196ad"
COLOR_SUCCESS = "#52d99b"


STYLE = f"""
QWidget {{
    background: {COLOR_BACKGROUND};
    color: {COLOR_TEXT};
    font-family: "DejaVu Sans";
    font-size: 13px;
}}

QMainWindow {{
    background: {COLOR_BACKGROUND};
}}

QLabel#brand {{
    color: {COLOR_ACCENT};
    font-size: 27px;
    font-weight: bold;
}}

QLabel#subtitle {{
    color: {COLOR_MUTED};
    font-size: 12px;
}}

QLabel#heading {{
    font-size: 17px;
    font-weight: bold;
}}

QPushButton {{
    background: {COLOR_PANEL};
    border: 1px solid {COLOR_BORDER};
    border-radius: 5px;
    padding: 8px 12px;
}}

QPushButton:hover {{
    background: #1c334c;
    border-color: {COLOR_ACCENT};
}}

QPushButton:pressed {{
    background: #17486c;
}}

QPushButton:disabled {{
    color: #46576b;
    background: #101721;
}}

QPushButton#primary {{
    background: #12649d;
    border-color: {COLOR_ACCENT};
    color: white;
    font-weight: bold;
}}

QPushButton#primary:disabled {{
    color: #46576b;
    background: #101721;
    border-color: {COLOR_BORDER};
}}

QLineEdit, QListWidget, QTableWidget, QPlainTextEdit {{
    background: {COLOR_INPUT};
    border: 1px solid {COLOR_BORDER};
    border-radius: 5px;
    padding: 5px;
    selection-background-color: #174a70;
}}

QListWidget::item {{
    padding: 11px;
    border-radius: 4px;
}}

QListWidget::item:selected {{
    background: #174a70;
    color: white;
}}

QHeaderView::section {{
    background: {COLOR_PANEL};
    color: {COLOR_MUTED};
    border: none;
    border-bottom: 1px solid {COLOR_BORDER};
    padding: 8px;
}}

QTableWidget {{
    gridline-color: {COLOR_BORDER};
}}

QPlainTextEdit {{
    font-family: "DejaVu Sans Mono";
    color: {COLOR_SUCCESS};
    font-size: 12px;
}}

QSplitter::handle {{
    background: {COLOR_BORDER};
    width: 3px;
    height: 3px;
}}

QStatusBar {{
    color: {COLOR_MUTED};
    border-top: 1px solid {COLOR_BORDER};
}}

QScrollBar:vertical {{
    background: {COLOR_INPUT};
    width: 10px;
}}

QScrollBar::handle:vertical {{
    background: #30475f;
    min-height: 25px;
    border-radius: 4px;
}}
"""


class ArchonWindow(QMainWindow):
    def __init__(self, database=None):
        super().__init__()

        self.db = database if database is not None else ArchonDatabase()

        self.setWindowTitle(f"{APP_NAME} | {VERSION}")
        self.resize(WINDOW_WIDTH, WINDOW_HEIGHT)
        self.setMinimumSize(MIN_WIDTH, MIN_HEIGHT)

        self.command_controller = CommandController(self)
        self.build_interface()

        from archon_output_export import OutputExportController

        self.output_export = OutputExportController(
            self, self.output_export_toolbar
        )

        from archon_categories import CategoryController
        self.categories = CategoryController(self)
        self.categories.install()

        self.refresh_profiles()

        self.log("BlueCore Archon initialized.")
        self.log(f"Version: {VERSION}")
        self.log("Profile management ready.")

        from archon_button_view import install_button_view
        self.command_button_view = install_button_view(
            self.command_controller,
            self.command_table
        )

        from archon_favorites import FavoritesController

        self.favorites = FavoritesController(self)
        self.favorites.install()

        from archon_search import CommandSearch

        self.command_search = CommandSearch(self)

        from archon_export import ExportController

        self.export_controller = ExportController(self)
        self.export_controller.install()

        from archon_import import ImportController

        self.import_controller = ImportController(self)
        self.import_controller.install()

        from archon_desktop import DesktopController

        self.desktop_controller = DesktopController(
            self,
            VERSION,
            MILESTONE
        )

        self.desktop_controller.install()

        from archon_workflows import WorkflowController

        self.workflows = WorkflowController(self)

        from archon_shortcuts import ShortcutController

        self.shortcuts = ShortcutController(self)

    def build_interface(self):
        central = QWidget()
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(16, 14, 16, 10)
        root.setSpacing(12)

        header = QHBoxLayout()
        branding = QVBoxLayout()

        brand = QLabel("BLUECORE ARCHON")
        brand.setObjectName("brand")

        subtitle = QLabel("DEFINE. CONTROL. EXECUTE.")
        subtitle.setObjectName("subtitle")

        branding.addWidget(brand)
        branding.addWidget(subtitle)

        from archon_desktop import application_icon, HEADER_LOGO_SIZE

        self.header_logo = QLabel()
        self.header_logo.setObjectName("archonHeaderLogo")

        self.header_logo.setFixedSize(
            HEADER_LOGO_SIZE,
            HEADER_LOGO_SIZE
        )

        self.header_logo.setPixmap(
            application_icon().pixmap(
                HEADER_LOGO_SIZE,
                HEADER_LOGO_SIZE
            )
        )

        self.header_logo.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.header_logo.setStyleSheet(
            "background: transparent;"
            "border: none;"
        )

        header.addWidget(
            self.header_logo,
            0,
            Qt.AlignmentFlag.AlignVCenter
        )

        header.addLayout(branding)
        header.addStretch()

        version = QLabel(f"{VERSION}  |  {MILESTONE}")
        version.setObjectName("subtitle")
        header.addWidget(version)

        root.addLayout(header)

        vertical = QSplitter(Qt.Orientation.Vertical)
        horizontal = QSplitter(Qt.Orientation.Horizontal)

        # PROFILE SIDEBAR

        sidebar = QWidget()
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 8, 0)

        profile_heading = QLabel("Profiles")
        profile_heading.setObjectName("heading")
        sidebar_layout.addWidget(profile_heading)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search profiles...")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.search_changed)
        sidebar_layout.addWidget(self.search)

        self.profile_list = QListWidget()
        self.profile_list.setVerticalScrollMode(
            QAbstractItemView.ScrollMode.ScrollPerPixel
        )
        self.profile_list.currentItemChanged.connect(
            self.profile_changed
        )
        sidebar_layout.addWidget(self.profile_list, 1)

        self.new_button = QPushButton("+ New profile")
        self.new_button.setObjectName("primary")
        self.new_button.clicked.connect(self.create_profile)
        sidebar_layout.addWidget(self.new_button)

        self.rename_button = QPushButton("Rename")
        self.rename_button.clicked.connect(self.rename_profile)

        self.duplicate_button = QPushButton("Duplicate")
        self.duplicate_button.clicked.connect(
            self.duplicate_profile
        )

        actions = QHBoxLayout()
        actions.addWidget(self.rename_button)
        actions.addWidget(self.duplicate_button)
        sidebar_layout.addLayout(actions)

        self.delete_button = QPushButton("Delete profile")
        self.delete_button.clicked.connect(self.delete_profile)
        sidebar_layout.addWidget(self.delete_button)

        horizontal.addWidget(sidebar)

        # COMMAND WORKSPACE

        workspace = QWidget()
        workspace_layout = QVBoxLayout(workspace)
        workspace_layout.setContentsMargins(8, 0, 0, 0)

        self.workspace_heading = QLabel("Command workspace")
        self.workspace_heading.setObjectName("heading")
        workspace_layout.addWidget(self.workspace_heading)

        self.workspace_description = QLabel(
            "Create or select a profile to get started."
        )
        self.workspace_description.setObjectName("subtitle")
        self.workspace_description.setWordWrap(True)
        workspace_layout.addWidget(self.workspace_description)

        self.command_table = QTableWidget(0, 3)
        self.command_table.setHorizontalHeaderLabels(
            ["Name", "Command", "Description"]
        )

        self.command_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.command_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.command_table.verticalHeader().setVisible(False)
        self.command_table.verticalHeader().setDefaultSectionSize(30)

        table_header = self.command_table.horizontalHeader()
        table_header.setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )
        table_header.setStretchLastSection(True)

        self.command_table.setColumnWidth(0, 160)
        self.command_table.setColumnWidth(1, 260)

        workspace_layout.addWidget(self.command_table, 1)

        self.command_controller.build_toolbar(
            workspace_layout
        )

        horizontal.addWidget(workspace)
        horizontal.setSizes([SIDEBAR_WIDTH, 800])
        horizontal.setStretchFactor(0, 0)
        horizontal.setStretchFactor(1, 1)
        horizontal.setChildrenCollapsible(False)

        vertical.addWidget(horizontal)

        # OUTPUT PANEL

        output_panel = QWidget()
        output_layout = QVBoxLayout(output_panel)
        output_layout.setContentsMargins(0, 8, 0, 0)

        from archon_quick_command import QuickCommandBar

        self.quick_command = QuickCommandBar(self)

        output_layout.addWidget(
            self.quick_command
        )

        output_header = QHBoxLayout()

        output_label = QLabel("Terminal output")
        output_label.setObjectName("heading")
        output_header.addWidget(output_label)
        output_header.addStretch()

        copy_button = QPushButton("Copy")
        copy_button.clicked.connect(self.copy_output)
        output_header.addWidget(copy_button)

        clear_button = QPushButton("Clear")
        clear_button.clicked.connect(self.clear_output)
        output_header.addWidget(clear_button)

        output_layout.addLayout(output_header)
        self.output_export_toolbar = output_header
        self.workflow_toolbar = output_header

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setMaximumBlockCount(5000)
        output_layout.addWidget(self.output)

        from archon_terminal_tabs import TerminalTabs

        self.terminal_tabs = TerminalTabs(
            self, output_layout
        )

        vertical.addWidget(output_panel)
        vertical.setSizes([330, OUTPUT_HEIGHT])
        vertical.setStretchFactor(0, 1)
        vertical.setStretchFactor(1, 1)
        vertical.setChildrenCollapsible(False)

        root.addWidget(vertical, 1)

        self.statusBar().showMessage("Ready")

    def log(self, message):
        self.output.appendPlainText(f"[ARCHON] {message}")

    def copy_output(self):
        QApplication.clipboard().setText(
            self.output.toPlainText()
        )

    def clear_output(self):
        self.output.clear()

    def selected_profile(self):
        item = self.profile_list.currentItem()

        if item is None:
            return None

        profile_id = item.data(Qt.ItemDataRole.UserRole)

        if profile_id is None:
            return None

        return (profile_id, item.text())

    def search_changed(self, _text):
        self.refresh_profiles()

    def refresh_profiles(
        self,
        selected_id=None,
        preserve_selection=True,
        preserve_scroll=False,
        expand_selected=True,
        select_first=True,
        anchor_category=None
    ):
        from archon_categories import CATEGORY_ROLE

        widget = self.profile_list
        scrollbar = widget.verticalScrollBar()

        old_scroll = scrollbar.value()
        anchor_offset = None

        if anchor_category is not None:
            for row in range(widget.count()):
                item = widget.item(row)

                if item.data(CATEGORY_ROLE) == anchor_category:
                    anchor_offset = (
                        widget.visualItemRect(item).top()
                    )
                    break

        if selected_id is None and preserve_selection:
            selected = self.selected_profile()

            if selected:
                selected_id = selected[0]

        previous = widget.blockSignals(True)
        widget.setUpdatesEnabled(False)

        try:
            widget.clear()

            target = self.categories.populate(
                selected_id,
                expand_selected=expand_selected,
                select_first=select_first
            )

            if target is not None:
                widget.setCurrentItem(target)

            widget.doItemsLayout()

            if preserve_scroll:
                scrollbar.setValue(old_scroll)

                if anchor_offset is not None:
                    for row in range(widget.count()):
                        item = widget.item(row)

                        if item.data(CATEGORY_ROLE) != anchor_category:
                            continue

                        current_offset = (
                            widget.visualItemRect(item).top()
                        )

                        difference = (
                            current_offset - anchor_offset
                        )

                        if (
                            widget.verticalScrollMode()
                            == QAbstractItemView.ScrollMode.ScrollPerPixel
                        ):
                            scrollbar.setValue(
                                scrollbar.value() + difference
                            )

                        break

        finally:
            widget.setUpdatesEnabled(True)
            widget.blockSignals(previous)

        self.profile_changed()

        favorites = getattr(self, "favorites", None)

        if favorites is not None:
            favorites.update_controls()

    def profile_changed(self, *_args):
        selected = self.selected_profile()
        enabled = selected is not None

        categories = getattr(self, "categories", None)

        if categories is not None:
            if selected is not None:
                categories.profile_selected()
            else:
                categories.update_highlight()

        self.rename_button.setEnabled(enabled)
        self.duplicate_button.setEnabled(enabled)
        self.delete_button.setEnabled(enabled)

        self.command_table.blockSignals(True)
        self.command_table.clearSelection()
        self.command_table.setRowCount(0)

        if not selected:
            self.workspace_heading.setText("Command workspace")
            self.workspace_description.setText(
                "Create or select a profile to get started."
            )
            self.command_table.blockSignals(False)
            self.command_controller.update_controls()
            self.statusBar().showMessage("No profile selected")

            search = getattr(
                self, "command_search", None
            )

            if search is not None:
                search.apply()

            exporter = getattr(
                self, "export_controller", None
            )

            if exporter is not None:
                exporter.update_controls()

            return

        profile_id, name = selected

        self.workspace_heading.setText(name)

        commands = self.db.commands(profile_id)

        self.workspace_description.setText(
            f"{len(commands)} saved command(s)"
        )

        self.command_table.setRowCount(len(commands))

        for row, command in enumerate(commands):
            for column, field in enumerate(
                ["name", "command", "description"]
            ):
                item = QTableWidgetItem(command[field] or "")
                item.setData(
                    Qt.ItemDataRole.UserRole, command["id"]
                )
                self.command_table.setItem(row, column, item)

        self.command_table.blockSignals(False)
        self.command_controller.update_controls()
        self.statusBar().showMessage(f"Selected profile: {name}")

        search = getattr(
            self, "command_search", None
        )

        if search is not None:
            search.apply()

        exporter = getattr(
            self, "export_controller", None
        )

        if exporter is not None:
            exporter.update_controls()

    def show_error(self, error):
        if isinstance(error, sqlite3.IntegrityError):
            message = "A profile with this name already exists."
        else:
            message = str(error)

        QMessageBox.warning(self, APP_NAME, message)

    def reveal_profile(self, profile_id):
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self.refresh_profiles(profile_id)

    def create_profile(self):
        name, accepted = QInputDialog.getText(
            self,
            "New profile",
            "Profile name:"
        )

        if not accepted:
            return

        try:
            profile_id = self.categories.create_profile(name)
            self.reveal_profile(profile_id)
            self.log(f"Profile created: {name.strip()}")

        except (ValueError, sqlite3.Error) as error:
            self.show_error(error)

    def rename_profile(self):
        selected = self.selected_profile()

        if not selected:
            return

        profile_id, old_name = selected

        name, accepted = QInputDialog.getText(
            self,
            "Rename profile",
            "New profile name:",
            text=old_name
        )

        if not accepted:
            return

        try:
            self.db.rename_profile(profile_id, name)
            self.reveal_profile(profile_id)
            self.log(
                f"Profile renamed: {old_name} -> {name.strip()}"
            )

        except (ValueError, sqlite3.Error) as error:
            self.show_error(error)

    def duplicate_profile(self):
        selected = self.selected_profile()

        if not selected:
            return

        profile_id, old_name = selected

        name, accepted = QInputDialog.getText(
            self,
            "Duplicate profile",
            "New profile name:",
            text=f"{old_name} Copy"
        )

        if not accepted:
            return

        try:
            new_id = self.db.duplicate_profile(profile_id, name)
            self.categories.database.move(
                new_id,
                self.categories.database.category_for(profile_id)
            )
            self.reveal_profile(new_id)
            self.log(f"Profile duplicated: {name.strip()}")

        except (ValueError, sqlite3.Error) as error:
            self.show_error(error)

    def delete_profile(self):
        selected = self.selected_profile()

        if not selected:
            return

        profile_id, name = selected

        answer = QMessageBox.question(
            self,
            "Delete profile",
            f"Delete '{name}' and all its saved commands?\n\n"
            "This cannot be undone.",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            self.db.delete_profile(profile_id)
            self.refresh_profiles()
            self.log(f"Profile deleted: {name}")

        except sqlite3.Error as error:
            self.show_error(error)

    def closeEvent(self, event):
        self._archon_closing = True
        self.command_controller.shutdown()
        self.db.close()
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)

    window = ArchonWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
