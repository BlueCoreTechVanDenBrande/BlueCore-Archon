import sqlite3

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QPushButton,
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QLabel,
    QMessageBox,
)

# ==================================================
# CONFIGURATION
# ==================================================

FAVORITES_WIDTH = 900
FAVORITES_HEIGHT = 480
FAVORITES_BUTTON_TEXT = "★ Favorites"


class FavoritesDatabase:

    def __init__(self, database):
        self.database = database
        self.connection = database.connection

        with self.connection:
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS favorites (
                    command_id INTEGER PRIMARY KEY,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(command_id)
                        REFERENCES commands(id)
                        ON DELETE CASCADE
                )
            """)

    def contains(self, command_id):
        return self.connection.execute("""
            SELECT 1 FROM favorites
            WHERE command_id = ?
        """, (command_id,)).fetchone() is not None

    def add(self, command_id):
        if self.database.get_command(command_id) is None:
            raise ValueError("Command not found.")

        with self.connection:
            self.connection.execute("""
                INSERT OR IGNORE INTO favorites(command_id)
                VALUES (?)
            """, (command_id,))

    def remove(self, command_id):
        with self.connection:
            self.connection.execute("""
                DELETE FROM favorites
                WHERE command_id = ?
            """, (command_id,))

    def toggle(self, command_id):
        if self.contains(command_id):
            self.remove(command_id)
            return False

        self.add(command_id)
        return True

    def records(self):
        return self.connection.execute("""
            SELECT commands.*,
                   profiles.name AS profile_name,
                   favorites.created_at AS favorite_since
            FROM favorites
            JOIN commands
                ON commands.id = favorites.command_id
            JOIN profiles
                ON profiles.id = commands.profile_id
            ORDER BY commands.name COLLATE NOCASE,
                     profiles.name COLLATE NOCASE
        """).fetchall()

    def count(self):
        return self.connection.execute("""
            SELECT COUNT(*) FROM favorites
        """).fetchone()[0]


class FavoritesDialog(QDialog):

    def __init__(self, controller):
        super().__init__(controller.window)

        self.controller = controller
        self.database = controller.database
        self.selected_id = None
        self.requested_action = None

        self.setWindowTitle(
            "BlueCore Archon - Favorites"
        )

        self.resize(
            FAVORITES_WIDTH,
            FAVORITES_HEIGHT
        )

        root = QVBoxLayout(self)

        self.summary = QLabel()
        root.addWidget(self.summary)

        self.table = QTableWidget(0, 4)

        self.table.setHorizontalHeaderLabels([
            "Command name",
            "Profile",
            "Command",
            "Description",
        ])

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.table.setAlternatingRowColors(True)

        header = self.table.horizontalHeader()

        header.setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )

        header.setStretchLastSection(True)

        self.table.setColumnWidth(0, 180)
        self.table.setColumnWidth(1, 140)
        self.table.setColumnWidth(2, 280)

        self.table.itemSelectionChanged.connect(
            self.update_controls
        )

        self.table.cellDoubleClicked.connect(
            lambda *_: self.choose("select")
        )

        root.addWidget(self.table, 1)

        controls = QHBoxLayout()

        self.select_button = QPushButton(
            "Go to command"
        )

        self.run_button = QPushButton("Run")

        self.run_button.setObjectName(
            "primary"
        )

        self.terminal_button = QPushButton(
            "Run in Terminal"
        )

        self.remove_button = QPushButton(
            "Remove favorite"
        )

        close_button = QPushButton("Close")

        self.select_button.clicked.connect(
            lambda: self.choose("select")
        )

        self.run_button.clicked.connect(
            lambda: self.choose("run")
        )

        self.terminal_button.clicked.connect(
            lambda: self.choose("terminal")
        )

        self.remove_button.clicked.connect(
            self.remove_selected
        )

        close_button.clicked.connect(
            self.reject
        )

        controls.addWidget(self.select_button)
        controls.addWidget(self.run_button)
        controls.addWidget(self.terminal_button)
        controls.addWidget(self.remove_button)
        controls.addStretch()
        controls.addWidget(close_button)

        root.addLayout(controls)

        self.refresh()

    def current_command_id(self):
        row = self.table.currentRow()

        if row < 0:
            return None

        item = self.table.item(row, 0)

        if item is None or not item.isSelected():
            return None

        return item.data(
            Qt.ItemDataRole.UserRole
        )

    def refresh(self):
        records = self.database.records()

        self.table.blockSignals(True)
        self.table.clearSelection()
        self.table.setRowCount(len(records))

        for row, record in enumerate(records):
            for column, field in enumerate((
                "name",
                "profile_name",
                "command",
                "description",
            )):
                item = QTableWidgetItem(
                    record[field] or ""
                )

                item.setData(
                    Qt.ItemDataRole.UserRole,
                    record["id"]
                )

                item.setToolTip(item.text())

                self.table.setItem(
                    row, column, item
                )

        self.table.blockSignals(False)

        self.summary.setText(
            f"{len(records)} favorite command(s)"
        )

        self.update_controls()

    def update_controls(self):
        selected = (
            self.current_command_id() is not None
        )

        busy = self.controller.commands.busy()

        self.select_button.setEnabled(selected)

        self.run_button.setEnabled(
            selected and not busy
        )

        terminal = (
            self.controller.commands.terminal
        )

        self.terminal_button.setEnabled(
            selected
            and terminal.button.isEnabled()
        )

        self.remove_button.setEnabled(selected)

    def choose(self, action):
        command_id = self.current_command_id()

        if command_id is None:
            return

        if (
            action == "run"
            and self.controller.commands.busy()
        ):
            return

        self.selected_id = command_id
        self.requested_action = action

        self.accept()

    def remove_selected(self):
        command_id = self.current_command_id()

        if command_id is None:
            return

        self.database.remove(command_id)

        self.controller.update_count()

        search = getattr(
            self.controller.window,
            "command_search",
            None
        )

        if search is not None:
            search.apply()

        self.refresh()


class FavoritesController:

    def __init__(self, window):
        self.window = window
        self.commands = window.command_controller
        self.database = FavoritesDatabase(window.db)

        self.sidebar_button = None
        self.toggle_button = None

    def install(self):
        sidebar = (
            self.window.profile_list.parentWidget()
        )

        layout = sidebar.layout()

        self.sidebar_button = QPushButton(
            FAVORITES_BUTTON_TEXT
        )

        self.sidebar_button.setToolTip(
            "Access favorite commands from all profiles"
        )

        self.sidebar_button.clicked.connect(
            self.show
        )

        index = layout.indexOf(
            self.window.profile_list
        )

        if index < 0:
            raise RuntimeError(
                "Profile sidebar layout not found."
            )

        layout.insertWidget(
            index, self.sidebar_button
        )

        self.toggle_button = QPushButton(
            "☆ Add to Favorites"
        )

        self.toggle_button.clicked.connect(
            self.toggle_selected
        )

        view = self.window.command_button_view

        view.toolbar.insertWidget(
            2, self.toggle_button
        )

        self.window.command_table.itemSelectionChanged.connect(
            self.update_controls
        )

        self.window.profile_list.currentItemChanged.connect(
            self.update_controls
        )

        self.update_controls()

    def update_count(self):
        if self.sidebar_button is not None:
            self.sidebar_button.setText(
                f"{FAVORITES_BUTTON_TEXT} "
                f"({self.database.count()})"
            )

    def update_controls(self, *_args):
        self.update_count()

        if self.toggle_button is None:
            return

        command = self.commands.selected_command()

        self.toggle_button.setEnabled(
            command is not None
        )

        favorite = (
            command is not None
            and self.database.contains(command["id"])
        )

        self.toggle_button.setText(
            "★ Remove from Favorites"
            if favorite
            else "☆ Add to Favorites"
        )

    def toggle_selected(self):
        command = self.commands.selected_command()

        if command is not None:
            self.toggle(command["id"])

    def toggle(self, command_id):
        try:
            added = self.database.toggle(
                command_id
            )

            command = self.window.db.get_command(
                command_id
            )

            self.window.log(
                ("Added to Favorites: "
                 if added
                 else "Removed from Favorites: ")
                + command["name"]
            )

            self.update_controls()

            search = getattr(
                self.window,
                "command_search",
                None
            )

            if search is not None:
                search.apply()

        except (sqlite3.Error, ValueError) as error:
            self.window.show_error(error)

    def select_command(self, command_id):
        command = self.window.db.get_command(
            command_id
        )

        if command is None:
            return False

        self.window.reveal_profile(
            command["profile_id"]
        )

        return (
            self.window.command_button_view
            .select_command(command_id)
        )

    def show(self):
        dialog = FavoritesDialog(self)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            self.update_controls()
            return

        if not self.select_command(
            dialog.selected_id
        ):
            return

        if dialog.requested_action == "run":
            if not self.commands.busy():
                self.commands.run_command()

        elif dialog.requested_action == "terminal":
            self.commands.terminal.run_selected()

        self.update_controls()
