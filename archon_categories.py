import sqlite3

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QBrush
from PyQt6.QtWidgets import (
    QListWidgetItem,
    QPushButton,
    QMenu,
    QInputDialog,
    QMessageBox,
)


# ==================================================
# CONFIGURATION
# ==================================================

UNCATEGORIZED = "Uncategorized"

CATEGORY_COLOR = "#299cf0"
CATEGORY_BACKGROUND = "#111b29"
ACTIVE_CATEGORY_BACKGROUND = "#174a70"
ACTIVE_CATEGORY_COLOR = "#ffffff"

CATEGORY_ROLE = int(Qt.ItemDataRole.UserRole) + 1

AUTO_CATEGORIES = (
    "Kali",
    "System",
    "Network",
    "Defensive",
    "Forensics",
    "Development",
    "Electronics",
    "Hardware",
    "Backup",
    "Cryptography",
    "Applications",
    "Containers",
    "Performance",
    "Recovery",
    "Files",
    "Media",
)

MAX_CATEGORY_NAME = 100


# ==================================================
# CATEGORY DATABASE
# ==================================================

class CategoryDatabase:

    def __init__(self, database):
        self.database = database
        self.connection = database.connection

        with self.connection:
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS profile_categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    collapsed INTEGER NOT NULL DEFAULT 1
                        CHECK(collapsed IN (0, 1))
                )
            """)

            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS profile_category_links (
                    profile_id INTEGER PRIMARY KEY,
                    category_id INTEGER,
                    FOREIGN KEY(profile_id)
                        REFERENCES profiles(id)
                        ON DELETE CASCADE,
                    FOREIGN KEY(category_id)
                        REFERENCES profile_categories(id)
                        ON DELETE SET NULL
                )
            """)

        self.initialize_navigation()
        self.sync_profiles()

    def initialize_navigation(self):
        with self.connection:
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS
                category_navigation_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)

            migrated = self.connection.execute("""
                SELECT value
                FROM category_navigation_settings
                WHERE key='collapsed_defaults_v1'
            """).fetchone()

            if migrated is None:
                self.connection.execute("""
                    UPDATE profile_categories
                    SET collapsed=1
                """)

                self.connection.execute("""
                    INSERT INTO category_navigation_settings
                    (key, value)
                    VALUES ('collapsed_defaults_v1', '1')
                """)

    @staticmethod
    def validate_name(name):
        name = str(name).strip()

        if not name:
            raise ValueError("Category name cannot be empty.")

        if len(name) > MAX_CATEGORY_NAME:
            raise ValueError("Category name is too long.")

        if name.casefold() == UNCATEGORIZED.casefold():
            raise ValueError("This category name is reserved.")

        return name

    @staticmethod
    def detect_category(name):
        prefix, separator, _rest = name.partition(" - ")

        if not separator:
            return None

        for category in AUTO_CATEGORIES:
            if prefix.casefold() == category.casefold():
                return category

        return None

    def categories(self):
        return self.connection.execute("""
            SELECT *
            FROM profile_categories
            ORDER BY name COLLATE NOCASE
        """).fetchall()

    def create(self, name):
        name = self.validate_name(name)

        with self.connection:
            cursor = self.connection.execute("""
                INSERT INTO profile_categories(name, collapsed)
                VALUES (?, 1)
            """, (name,))

        return cursor.lastrowid

    def rename(self, category_id, name):
        name = self.validate_name(name)

        with self.connection:
            cursor = self.connection.execute("""
                UPDATE profile_categories
                SET name=?
                WHERE id=?
            """, (name, category_id))

            if cursor.rowcount != 1:
                raise ValueError("Category not found.")

    def delete(self, category_id):
        with self.connection:
            self.connection.execute("""
                DELETE FROM profile_categories
                WHERE id=?
            """, (category_id,))

    def move(self, profile_id, category_id):
        with self.connection:
            self.connection.execute("""
                INSERT INTO profile_category_links(
                    profile_id,
                    category_id
                )
                VALUES (?, ?)
                ON CONFLICT(profile_id)
                DO UPDATE SET
                    category_id=excluded.category_id
            """, (profile_id, category_id))

    def category_for(self, profile_id):
        row = self.connection.execute("""
            SELECT category_id
            FROM profile_category_links
            WHERE profile_id=?
        """, (profile_id,)).fetchone()

        return row["category_id"] if row else None

    def assignments(self):
        return {
            row["profile_id"]: row["category_id"]
            for row in self.connection.execute("""
                SELECT profile_id, category_id
                FROM profile_category_links
            """)
        }

    def set_collapsed(self, category_id, collapsed):
        with self.connection:
            self.connection.execute("""
                UPDATE profile_categories
                SET collapsed=?
                WHERE id=?
            """, (int(bool(collapsed)), category_id))

    def sync_profiles(self):
        rows = self.connection.execute("""
            SELECT profiles.id, profiles.name
            FROM profiles
            LEFT JOIN profile_category_links
                ON profiles.id =
                   profile_category_links.profile_id
            WHERE profile_category_links.profile_id IS NULL
        """).fetchall()

        if not rows:
            return

        with self.connection:
            for profile in rows:
                name = self.detect_category(profile["name"])
                category_id = None

                if name is not None:
                    self.connection.execute("""
                        INSERT OR IGNORE
                        INTO profile_categories(name, collapsed)
                        VALUES (?, 1)
                    """, (name,))

                    category_id = self.connection.execute("""
                        SELECT id
                        FROM profile_categories
                        WHERE name=? COLLATE NOCASE
                    """, (name,)).fetchone()["id"]

                self.connection.execute("""
                    INSERT INTO profile_category_links(
                        profile_id,
                        category_id
                    )
                    VALUES (?, ?)
                """, (profile["id"], category_id))


# ==================================================
# CATEGORY INTERFACE
# ==================================================

class CategoryController:

    def __init__(self, window):
        self.window = window
        self.database = CategoryDatabase(window.db)

        self.active_category_id = None

        self.button = None
        self.menu = None

    def install(self):
        sidebar = self.window.profile_list.parentWidget()
        layout = sidebar.layout()

        self.button = QPushButton("Categories")
        self.button.setToolTip(
            "Create, organize and manage profile categories."
        )

        self.menu = QMenu(self.button)

        self.menu.addAction(
            "New category...",
            self.create_category
        )

        self.menu.addAction(
            "Rename category...",
            self.rename_category
        )

        self.menu.addAction(
            "Delete category...",
            self.delete_category
        )

        self.menu.addSeparator()

        self.move_action = self.menu.addAction(
            "Move selected profile...",
            self.move_profile
        )

        self.menu.addSeparator()

        self.menu.addAction(
            "Select Uncategorized",
            self.clear_active_category
        )

        self.menu.addSeparator()

        self.menu.addAction(
            "Expand all",
            lambda: self.set_all(False)
        )

        self.menu.addAction(
            "Collapse all",
            lambda: self.set_all(True)
        )

        self.menu.aboutToShow.connect(
            self.update_controls
        )

        self.button.setMenu(self.menu)

        index = layout.indexOf(
            self.window.profile_list
        )

        if index < 0:
            raise RuntimeError(
                "Profile sidebar layout not found."
            )

        layout.insertWidget(index, self.button)

        self.window.profile_list.itemClicked.connect(
            self.item_clicked
        )

    def set_active_category(self, category_id):
        if category_id is not None:
            valid = any(
                row["id"] == category_id
                for row in self.database.categories()
            )

            if not valid:
                category_id = None

        self.active_category_id = category_id
        self.update_highlight()

    def update_highlight(self):
        widget = self.window.profile_list

        for row in range(widget.count()):
            item = widget.item(row)
            category_id = item.data(CATEGORY_ROLE)

            if category_id is None:
                continue

            active = (
                category_id == self.active_category_id
            )

            item.setForeground(
                QBrush(QColor(
                    ACTIVE_CATEGORY_COLOR
                    if active
                    else CATEGORY_COLOR
                ))
            )

            item.setBackground(
                QBrush(QColor(
                    ACTIVE_CATEGORY_BACKGROUND
                    if active
                    else CATEGORY_BACKGROUND
                ))
            )

        self.update_profile_button()

    def update_profile_button(self):
        button = self.window.new_button

        name = None

        for row in self.database.categories():
            if row["id"] == self.active_category_id:
                name = row["name"]
                break

        if name is None:
            button.setToolTip(
                "Create a profile in Uncategorized."
            )
        else:
            button.setToolTip(
                f"Create a profile in {name}."
            )

    def profile_selected(self):
        selected = self.window.selected_profile()

        if selected is not None:
            self.set_active_category(
                self.database.category_for(selected[0])
            )

    def create_profile(self, name):
        category_id = self.active_category_id

        if category_id is not None:
            valid = any(
                row["id"] == category_id
                for row in self.database.categories()
            )

            if not valid:
                category_id = None

        name = self.window.db.validate_name(name)

        with self.database.connection:
            cursor = self.database.connection.execute(
                "INSERT INTO profiles(name) VALUES (?)",
                (name,)
            )

            profile_id = cursor.lastrowid

            self.database.connection.execute("""
                INSERT INTO profile_category_links(
                    profile_id,
                    category_id
                )
                VALUES (?, ?)
            """, (profile_id, category_id))

        return profile_id

    def clear_active_category(self):
        self.set_active_category(None)

    def update_controls(self):
        self.move_action.setEnabled(
            self.window.selected_profile() is not None
        )

    def show_error(self, error):
        QMessageBox.warning(
            self.window,
            "Profile categories",
            str(error)
        )

    def choose_category(
        self,
        title,
        include_uncategorized=False
    ):
        rows = self.database.categories()

        choices = [
            (row["name"], row["id"])
            for row in rows
        ]

        if include_uncategorized:
            choices.insert(
                0, (UNCATEGORIZED, None)
            )

        if not choices:
            QMessageBox.information(
                self.window,
                title,
                "No categories available."
            )

            return False, None

        name, accepted = QInputDialog.getItem(
            self.window,
            title,
            "Category:",
            [item[0] for item in choices],
            0,
            False
        )

        if not accepted:
            return False, None

        for label, category_id in choices:
            if label == name:
                return True, category_id

        return False, None

    def create_category(self):
        name, accepted = QInputDialog.getText(
            self.window,
            "New category",
            "Category name:"
        )

        if not accepted:
            return

        try:
            category_id = self.database.create(name)

            self.window.refresh_profiles(
                preserve_selection=False,
                preserve_scroll=True,
                expand_selected=False,
                select_first=False
            )

            self.set_active_category(category_id)

        except (ValueError, sqlite3.Error) as error:
            self.show_error(error)

    def rename_category(self):
        accepted, category_id = self.choose_category(
            "Rename category"
        )

        if not accepted:
            return

        row = next(
            row for row in self.database.categories()
            if row["id"] == category_id
        )

        name, accepted = QInputDialog.getText(
            self.window,
            "Rename category",
            "New category name:",
            text=row["name"]
        )

        if not accepted:
            return

        try:
            self.database.rename(category_id, name)
            self.window.refresh_profiles(
                preserve_scroll=True,
                expand_selected=False
            )

        except (ValueError, sqlite3.Error) as error:
            self.show_error(error)

    def delete_category(self):
        accepted, category_id = self.choose_category(
            "Delete category"
        )

        if not accepted:
            return

        answer = QMessageBox.question(
            self.window,
            "Delete category",
            "Delete this category?\n\n"
            "All its profiles and commands will be "
            "preserved and moved to Uncategorized.",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            self.database.delete(category_id)

            if self.active_category_id == category_id:
                self.active_category_id = None

            self.window.refresh_profiles(
                preserve_scroll=True,
                expand_selected=False
            )

        except sqlite3.Error as error:
            self.show_error(error)

    def move_profile(self):
        selected = self.window.selected_profile()

        if selected is None:
            return

        accepted, category_id = self.choose_category(
            "Move profile",
            include_uncategorized=True
        )

        if not accepted:
            return

        try:
            self.database.move(
                selected[0],
                category_id
            )

            self.window.reveal_profile(selected[0])

        except sqlite3.Error as error:
            self.show_error(error)

    def set_all(self, collapsed):
        for row in self.database.categories():
            self.database.set_collapsed(
                row["id"], collapsed
            )

        self.window.refresh_profiles(
            preserve_selection=True,
            preserve_scroll=True,
            expand_selected=False,
            select_first=False
        )

    def item_clicked(self, item):
        category_id = item.data(CATEGORY_ROLE)

        if category_id is None:
            self.profile_selected()
            return

        row = next(
            (
                row
                for row in self.database.categories()
                if row["id"] == category_id
            ),
            None
        )

        if row is None:
            return

        self.database.set_collapsed(
            category_id,
            not bool(row["collapsed"])
        )

        self.window.refresh_profiles(
            preserve_selection=True,
            preserve_scroll=True,
            expand_selected=False,
            select_first=False,
            anchor_category=category_id
        )

        self.set_active_category(category_id)

    def header_item(self, category, count, collapsed):
        arrow = "▸" if collapsed else "▾"

        item = QListWidgetItem(
            f'{arrow}  {category["name"]} ({count})'
        )

        item.setData(
            CATEGORY_ROLE,
            category["id"]
        )

        item.setFlags(
            Qt.ItemFlag.ItemIsEnabled
        )

        active = (
            category["id"] == self.active_category_id
        )

        item.setForeground(
            QBrush(QColor(
                ACTIVE_CATEGORY_COLOR
                if active
                else CATEGORY_COLOR
            ))
        )

        item.setBackground(
            QBrush(QColor(
                ACTIVE_CATEGORY_BACKGROUND
                if active
                else CATEGORY_BACKGROUND
            ))
        )

        font = item.font()
        font.setBold(True)
        item.setFont(font)

        item.setToolTip(
            "Click to expand or collapse this category."
        )

        return item

    @staticmethod
    def profile_item(profile):
        item = QListWidgetItem(profile["name"])

        item.setData(
            Qt.ItemDataRole.UserRole,
            profile["id"]
        )

        item.setToolTip(profile["name"])

        return item

    def populate(
        self,
        selected_id=None,
        expand_selected=True,
        select_first=True
    ):
        self.database.sync_profiles()

        widget = self.window.profile_list
        query = self.window.search.text()
        searching = bool(query.strip())

        profiles = self.window.db.profiles(query)
        assignments = self.database.assignments()
        categories = self.database.categories()

        grouped = {}

        for profile in profiles:
            category_id = assignments.get(
                profile["id"]
            )

            grouped.setdefault(
                category_id, []
            ).append(profile)

        target = None
        first = None

        def append_profile(profile):
            nonlocal target, first

            item = self.profile_item(profile)
            widget.addItem(item)

            if first is None:
                first = item

            if profile["id"] == selected_id:
                target = item

        for category in categories:
            category_id = category["id"]
            members = grouped.get(category_id, [])

            if searching and not members:
                continue

            collapsed = bool(category["collapsed"])

            if searching:
                collapsed = False

            if expand_selected and any(
                profile["id"] == selected_id
                for profile in members
            ):
                collapsed = False

                if not searching:
                    self.database.set_collapsed(
                        category_id, False
                    )

            widget.addItem(
                self.header_item(
                    category,
                    len(members),
                    collapsed
                )
            )

            if not collapsed:
                for profile in members:
                    append_profile(profile)

        # Preserve ordinary unassigned profile behavior.
        # This also keeps the original list-count tests valid.
        for profile in grouped.get(None, []):
            append_profile(profile)

        if target is not None:
            return target

        return first if select_first else None
