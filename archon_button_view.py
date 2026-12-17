from PyQt6.QtCore import Qt, QTimer
from archon_appearance import (
    AppearanceDialog,
    apply_appearance,
    reset_appearance,
    load_view,
    save_view,
)
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QPushButton,
    QLabel,
    QScrollArea,
    QStackedWidget,
    QSizePolicy,
    QMenu,
)

# ==================================================
# CONFIGURATION
# ==================================================

BUTTON_COLUMNS = 3
BUTTON_MIN_HEIGHT = 76
BUTTON_MIN_WIDTH = 130
BUTTON_SPACING = 10
DEFAULT_VIEW = 0

BUTTON_STYLE = """
QPushButton {
    background-color: #142c40;
    color: #e8f2ff;
    border: 1px solid #285675;
    border-radius: 6px;
    padding: 12px;
    font-size: 13px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #194a6b;
    border-color: #299cf0;
}
QPushButton:pressed {
    background-color: #12649d;
}
QPushButton:disabled {
    background-color: #182331;
    color: #718096;
    border-color: #263544;
}
"""


class CommandButtonView(QWidget):
    def __init__(self, controller, table, parent=None):
        super().__init__(parent)

        self.controller = controller
        self.table = table
        self.buttons = {}
        self.refresh_pending = False

        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(0, 0, 0, 0)
        self.root.setSpacing(BUTTON_SPACING)

        self.toolbar = QHBoxLayout()

        self.list_button = QPushButton("List View")
        self.grid_button = QPushButton("Button View")

        self.list_button.setCheckable(True)
        self.grid_button.setCheckable(True)

        self.list_button.clicked.connect(
            lambda: self.set_view(0)
        )

        self.grid_button.clicked.connect(
            lambda: self.set_view(1)
        )

        self.toolbar.addWidget(self.list_button)
        self.toolbar.addWidget(self.grid_button)
        self.toolbar.addStretch()

        self.root.addLayout(self.toolbar)

        self.stack = QStackedWidget()
        self.stack.addWidget(self.table)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)

        self.container = QWidget()
        self.grid = QGridLayout(self.container)

        self.grid.setSpacing(BUTTON_SPACING)
        self.grid.setAlignment(
            Qt.AlignmentFlag.AlignTop
        )

        self.scroll.setWidget(self.container)
        self.stack.addWidget(self.scroll)

        self.root.addWidget(self.stack, 1)

        model = self.table.model()

        model.rowsInserted.connect(
            self.schedule_refresh
        )

        model.rowsRemoved.connect(
            self.schedule_refresh
        )

        model.modelReset.connect(
            self.schedule_refresh
        )

        model.dataChanged.connect(
            self.schedule_refresh
        )

        self.set_view(load_view())

    def set_view(self, index):
        self.stack.setCurrentIndex(index)
        save_view(index)

        self.list_button.setChecked(index == 0)
        self.grid_button.setChecked(index == 1)

        if index == 1:
            self.refresh()

    def schedule_refresh(self, *_args):
        if self.refresh_pending:
            return

        self.refresh_pending = True

        QTimer.singleShot(
            0, self.refresh
        )

    def clear_buttons(self):
        self.buttons.clear()

        while self.grid.count():
            item = self.grid.takeAt(0)
            widget = item.widget()

            if widget is not None:
                widget.hide()
                widget.deleteLater()

    def command_rows(self):
        records = []

        for row in range(self.table.rowCount()):
            if self.table.isRowHidden(row):
                continue

            item = self.table.item(row, 0)

            if item is None:
                continue

            command_id = item.data(
                Qt.ItemDataRole.UserRole
            )

            if command_id is None:
                continue

            records.append(
                (command_id, item.text())
            )

        return records

    def refresh(self):
        self.refresh_pending = False

        if getattr(
            self.controller.window,
            "_archon_closing",
            False
        ):
            return

        search = getattr(
            self.controller.window,
            "command_search",
            None
        )

        if search is not None:
            search.apply(refresh_grid=False)

        self.clear_buttons()

        records = self.command_rows()

        if not records:
            empty = QLabel(
                "No matching commands."
                if search is not None and search.active()
                else "No commands in this profile."
            )

            empty.setAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            self.grid.addWidget(
                empty, 0, 0, 1, BUTTON_COLUMNS
            )

            return

        for index, (command_id, name) in enumerate(records):
            button = QPushButton(name)

            button.setMinimumHeight(
                BUTTON_MIN_HEIGHT
            )

            button.setMinimumWidth(
                BUTTON_MIN_WIDTH
            )

            button.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Fixed
            )

            button.setStyleSheet(BUTTON_STYLE)
            apply_appearance(button, command_id)

            button.setToolTip(
                "Run saved command: " + name
            )

            button.clicked.connect(
                lambda checked=False, cid=command_id:
                    self.execute_command(cid)
            )

            button.setContextMenuPolicy(
                Qt.ContextMenuPolicy.CustomContextMenu
            )

            button.customContextMenuRequested.connect(
                lambda position, cid=command_id, btn=button:
                    self.context_menu(cid, btn, position)
            )

            row = index // BUTTON_COLUMNS
            column = index % BUTTON_COLUMNS

            self.grid.addWidget(
                button, row, column
            )

            self.buttons[command_id] = button

        for column in range(BUTTON_COLUMNS):
            self.grid.setColumnStretch(column, 1)

        self.update_controls()

    def select_command(self, command_id):
        search = getattr(
            self.controller.window,
            "command_search",
            None
        )

        if search is not None:
            search.reveal_command(command_id)

        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)

            if item is None:
                continue

            if item.data(
                Qt.ItemDataRole.UserRole
            ) == command_id:

                self.table.setCurrentCell(row, 0)
                self.table.selectRow(row)

                self.controller.update_controls()

                return True

        return False

    def execute_command(self, command_id):
        if self.controller.busy():
            return

        if not self.select_command(command_id):
            return

        self.controller.run_command()

    def context_menu(self, command_id, button, position):
        if not self.select_command(command_id):
            return

        menu = QMenu(self)

        actions = {}

        for control in self.controller.buttons:
            if not isinstance(control, QPushButton):
                continue

            label = control.text().replace("&", "").strip()

            if label.lower() not in (
                "edit",
                "duplicate",
                "delete",
            ):
                continue

            action = menu.addAction(label)

            action.setEnabled(
                control.isEnabled()
            )

            actions[action] = control

        if actions:
            menu.addSeparator()

        customize = menu.addAction(
            "Customize button..."
        )

        reset = menu.addAction(
            "Reset button appearance"
        )

        favorites = getattr(
            self.controller.window,
            "favorites",
            None
        )

        favorite_action = None

        if favorites is not None:
            menu.addSeparator()

            favorite_action = menu.addAction(
                "★ Remove from Favorites"
                if favorites.database.contains(command_id)
                else "☆ Add to Favorites"
            )

        selected = menu.exec(
            button.mapToGlobal(position)
        )

        if (
            favorite_action is not None
            and selected == favorite_action
        ):
            favorites.toggle(command_id)

        elif selected == customize:
            dialog = AppearanceDialog(
                self,
                command_id,
                button.text()
            )

            if dialog.exec():
                self.refresh()

        elif selected == reset:
            reset_appearance(command_id)
            self.refresh()

        elif selected in actions:
            actions[selected].click()

    def update_controls(self):
        enabled = not self.controller.busy()

        for button in self.buttons.values():
            button.setEnabled(enabled)


def install_button_view(controller, table):
    parent = table.parentWidget()

    if parent is None:
        raise RuntimeError(
            "Command table has no parent."
        )

    layout = parent.layout()

    if layout is None:
        raise RuntimeError(
            "Command table parent has no layout."
        )

    def find_layout(current):
        for index in range(current.count()):
            item = current.itemAt(index)

            if item.widget() is table:
                return current

            child = item.layout()

            if child is not None:
                found = find_layout(child)

                if found is not None:
                    return found

        return None

    target = find_layout(layout)

    if target is None:
        raise RuntimeError(
            "Could not locate command table layout."
        )

    placeholder = QWidget(parent)

    old_item = target.replaceWidget(
        table, placeholder
    )

    if old_item is None:
        raise RuntimeError(
            "Could not replace command table."
        )

    view = CommandButtonView(
        controller, table, parent
    )

    placeholder_item = target.replaceWidget(
        placeholder, view
    )

    if placeholder_item is None:
        raise RuntimeError(
            "Could not install command button view."
        )

    placeholder.hide()
    placeholder.deleteLater()

    view.show()

    return view
