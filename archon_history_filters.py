from datetime import datetime, timedelta

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLineEdit,
    QComboBox,
    QPushButton,
    QLabel,
    QAbstractItemView,
)

# ==================================================
# CONFIGURATION
# ==================================================

SEARCH_PLACEHOLDER = "Search execution history..."

STATUS_OPTIONS = (
    "All statuses",
    "Running",
    "Completed",
    "Failed",
    "Failed to start",
    "Stopped",
    "Force stopped",
    "Crashed",
    "Interrupted",
)

DATE_OPTIONS = (
    "All dates",
    "Today",
    "Last 7 days",
    "Last 30 days",
)

SEARCH_FIELDS = (
    "command_name",
    "command",
    "working_directory",
    "status",
    "started_at",
    "exit_code",
)


def matches_history(
    record,
    query="",
    status="All statuses",
    date_filter="All dates",
    now=None
):
    terms = str(query or "").casefold().split()

    content = " ".join(
        str(record[field])
        if record[field] is not None
        else ""
        for field in SEARCH_FIELDS
    ).casefold()

    if not all(term in content for term in terms):
        return False

    if status != "All statuses":
        if record["status"] != status:
            return False

    if date_filter == "All dates":
        return True

    now = now or datetime.now().astimezone()

    try:
        started = datetime.fromisoformat(
            record["started_at"]
        )

        if started.tzinfo is not None:
            started = started.astimezone(now.tzinfo)

        started_date = started.date()

    except (ValueError, TypeError):
        return False

    today = now.date()

    if date_filter == "Today":
        return started_date == today

    if date_filter == "Last 7 days":
        return (
            today - timedelta(days=6)
            <= started_date <= today
        )

    if date_filter == "Last 30 days":
        return (
            today - timedelta(days=29)
            <= started_date <= today
        )

    return False


class HistoryFilters:

    def __init__(self, dialog, root):
        self.dialog = dialog
        self.table = dialog.table
        self.records = []
        self.applying = False

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        controls = QHBoxLayout()

        self.search = QLineEdit()

        self.search.setPlaceholderText(
            SEARCH_PLACEHOLDER
        )

        self.search.setClearButtonEnabled(True)

        self.status = QComboBox()
        self.status.addItems(STATUS_OPTIONS)

        self.date = QComboBox()
        self.date.addItems(DATE_OPTIONS)

        self.clear_button = QPushButton(
            "Clear filters"
        )

        controls.addWidget(self.search, 1)
        controls.addWidget(self.status)
        controls.addWidget(self.date)
        controls.addWidget(self.clear_button)

        root.insertLayout(1, controls)

        self.search.textChanged.connect(
            self.apply
        )

        self.status.currentTextChanged.connect(
            self.apply
        )

        self.date.currentTextChanged.connect(
            self.apply
        )

        self.clear_button.clicked.connect(
            self.clear
        )

        self.copy_button = QPushButton(
            "Copy command"
        )

        self.reuse_button = QPushButton(
            "Reuse command"
        )

        self.copy_button.clicked.connect(
            self.copy_selected
        )

        self.reuse_button.clicked.connect(
            self.reuse_selected
        )

        self.table.itemSelectionChanged.connect(
            self.update_controls
        )

        self.update_controls()

    def set_records(self, records):
        self.records = list(records)
        self.apply()

    def active(self):
        return bool(
            self.search.text().strip()
            or self.status.currentIndex() != 0
            or self.date.currentIndex() != 0
        )

    def apply(self, *_args):
        if self.applying:
            return

        self.applying = True

        try:
            visible = 0

            for row, record in enumerate(self.records):
                matches = matches_history(
                    record,
                    self.search.text(),
                    self.status.currentText(),
                    self.date.currentText()
                )

                self.table.setRowHidden(
                    row, not matches
                )

                if matches:
                    visible += 1

            current = self.table.currentRow()

            if (
                current >= 0
                and self.table.isRowHidden(current)
            ):
                self.table.clearSelection()
                self.table.setCurrentCell(-1, -1)

            total = self.dialog.database.count()

            if self.active():
                self.dialog.summary.setText(
                    f"Matching {visible} of "
                    f"{len(self.records)} loaded executions"
                    f" | Total: {total}"
                )

            else:
                self.dialog.summary.setText(
                    f"Showing {len(self.records)} "
                    f"of {total} executions"
                )

            self.clear_button.setEnabled(
                self.active()
            )

        finally:
            self.applying = False

        self.update_controls()

    def clear(self):
        widgets = (
            self.search,
            self.status,
            self.date
        )

        previous = [
            widget.blockSignals(True)
            for widget in widgets
        ]

        try:
            self.search.clear()
            self.status.setCurrentIndex(0)
            self.date.setCurrentIndex(0)

        finally:
            for widget, state in zip(
                widgets, previous
            ):
                widget.blockSignals(state)

        self.apply()

    def selected_record(self):
        row = self.table.currentRow()

        if row < 0 or row >= len(self.records):
            return None

        if self.table.isRowHidden(row):
            return None

        item = self.table.item(row, 0)

        if item is None or not item.isSelected():
            return None

        return self.records[row]

    def update_controls(self, *_args):
        record = self.selected_record()

        self.copy_button.setEnabled(
            record is not None
        )

        parent = self.dialog.parent()

        has_profile = (
            parent is not None
            and hasattr(parent, "selected_profile")
            and parent.selected_profile() is not None
        )

        self.reuse_button.setEnabled(
            record is not None and has_profile
        )

    def copy_selected(self):
        record = self.selected_record()

        if record is None:
            return False

        QApplication.clipboard().setText(
            record["command"]
        )

        return True

    def reuse_selected(self):
        record = self.selected_record()

        if record is None:
            return False

        parent = self.dialog.parent()

        if (
            parent is None
            or not hasattr(parent, "selected_profile")
            or parent.selected_profile() is None
        ):
            return False

        self.dialog.reuse_record = dict(record)
        self.dialog.accept()

        return True
