import sqlite3

from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QLineEdit,
    QLabel,
    QDialogButtonBox,
)

# ==================================================
# CONFIGURATION
# ==================================================

REVIEW_WIDTH = 680
REVIEW_HEIGHT = 300
MAX_NAME_LENGTH = 100


class HistoryReuseDialog(QDialog):

    def __init__(self, parent, record, profile_name):
        super().__init__(parent)

        self.setWindowTitle(
            "Review historical command"
        )

        self.resize(
            REVIEW_WIDTH,
            REVIEW_HEIGHT
        )

        root = QVBoxLayout(self)

        notice = QLabel(
            "Review the historical command before "
            "saving it to the selected profile. "
            "Saving does not execute the command."
        )

        notice.setWordWrap(True)

        root.addWidget(notice)

        form = QFormLayout()

        self.name = QLineEdit(
            str(record["command_name"])[:MAX_NAME_LENGTH]
        )

        self.name.setMaxLength(
            MAX_NAME_LENGTH
        )

        self.command = QLineEdit(
            str(record["command"])
        )

        self.directory = QLineEdit(
            str(record["working_directory"])
        )

        self.description = QLineEdit(
            "Reused from execution history"
        )

        form.addRow(
            "Profile:",
            QLabel(profile_name)
        )

        form.addRow("Name:", self.name)
        form.addRow("Command:", self.command)
        form.addRow("Directory:", self.directory)
        form.addRow("Description:", self.description)

        root.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        root.addWidget(buttons)

    def values(self):
        return (
            self.name.text(),
            self.command.text(),
            self.description.text(),
            self.directory.text(),
        )


def review_history_command(window, record):
    selected = window.selected_profile()

    if selected is None:
        return False

    profile_id, profile_name = selected

    dialog = HistoryReuseDialog(
        window, record, profile_name
    )

    while dialog.exec() == QDialog.DialogCode.Accepted:
        try:
            name, command, description, directory = (
                dialog.values()
            )

            command_id = window.db.create_command(
                profile_id,
                name,
                command,
                description,
                directory
            )

        except (ValueError, sqlite3.Error) as error:
            window.show_error(error)
            continue

        window.reveal_profile(profile_id)

        window.command_button_view.select_command(
            command_id
        )

        window.log(
            "Command restored from history: "
            + name.strip()
        )

        return True

    return False
