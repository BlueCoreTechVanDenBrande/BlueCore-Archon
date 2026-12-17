from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QCheckBox,
    QLabel,
)

# ==================================================
# CONFIGURATION
# ==================================================

SEARCH_PLACEHOLDER = "Search commands..."
SEARCH_MIN_WIDTH = 120
FAVORITES_LABEL = "Favorites only"
CLEAR_LABEL = "Clear"


def matches_search(values, query):
    terms = str(query or "").casefold().split()

    content = " ".join(
        str(value or "") for value in values
    ).casefold()

    return all(
        term in content for term in terms
    )


class CommandSearch(QWidget):

    def __init__(self, window):
        super().__init__(
            window.command_button_view
        )

        self.window = window
        self.view = window.command_button_view
        self.table = window.command_table
        self.applying = False

        root = QHBoxLayout(self)

        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        self.input = QLineEdit()

        self.input.setPlaceholderText(
            SEARCH_PLACEHOLDER
        )

        self.input.setMinimumWidth(
            SEARCH_MIN_WIDTH
        )

        self.input.setClearButtonEnabled(True)

        self.favorites_only = QCheckBox(
            FAVORITES_LABEL
        )

        self.clear_button = QPushButton(
            CLEAR_LABEL
        )

        self.counter = QLabel()

        self.counter.setObjectName(
            "subtitle"
        )

        root.addWidget(self.input, 1)
        root.addWidget(self.favorites_only)
        root.addWidget(self.clear_button)
        root.addWidget(self.counter)

        self.input.textChanged.connect(
            self.apply
        )

        self.favorites_only.toggled.connect(
            self.apply
        )

        self.clear_button.clicked.connect(
            self.clear
        )

        self.view.root.insertWidget(1, self)

        self.apply()

    def active(self):
        return bool(
            self.input.text().strip()
            or self.favorites_only.isChecked()
        )

    def row_matches(self, row):
        item = self.table.item(row, 0)

        if item is None:
            return False

        command_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        if command_id is None:
            return False

        if self.favorites_only.isChecked():
            if not self.window.favorites.database.contains(
                command_id
            ):
                return False

        values = []

        for column in range(
            self.table.columnCount()
        ):
            cell = self.table.item(
                row, column
            )

            values.append(
                cell.text()
                if cell is not None
                else ""
            )

        return matches_search(
            values,
            self.input.text()
        )

    def apply(self, *_args, refresh_grid=True):
        if self.applying:
            return

        if getattr(
            self.window,
            "_archon_closing",
            False
        ):
            return

        self.applying = True

        try:
            total = self.table.rowCount()
            visible = 0

            previous = self.table.blockSignals(True)

            try:
                for row in range(total):
                    matches = self.row_matches(row)

                    self.table.setRowHidden(
                        row, not matches
                    )

                    if matches:
                        visible += 1

                selected_row = self.table.currentRow()

                if (
                    selected_row >= 0
                    and self.table.isRowHidden(
                        selected_row
                    )
                ):
                    self.table.clearSelection()
                    self.table.setCurrentCell(-1, -1)

            finally:
                self.table.blockSignals(previous)

            self.counter.setText(
                f"{visible} / {total}"
            )

            self.clear_button.setEnabled(
                self.active()
            )

            self.window.command_controller.update_controls()

        finally:
            self.applying = False

        if refresh_grid:
            self.view.refresh()

    def clear(self):
        previous_input = self.input.blockSignals(True)

        previous_favorites = (
            self.favorites_only.blockSignals(True)
        )

        try:
            self.input.clear()
            self.favorites_only.setChecked(False)

        finally:
            self.input.blockSignals(previous_input)

            self.favorites_only.blockSignals(
                previous_favorites
            )

        self.apply()

    def reveal_command(self, command_id):
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)

            if item is None:
                continue

            if item.data(
                Qt.ItemDataRole.UserRole
            ) != command_id:
                continue

            if self.table.isRowHidden(row):
                self.clear()

            return True

        return False
