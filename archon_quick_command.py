from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QFileDialog,
)


# ==================================================
# CONFIGURATION
# ==================================================

QUICK_COMMAND_NAME = "Quick command"
MAX_COMMAND_LENGTH = 32768
MAX_DIRECTORY_LENGTH = 4096
DEFAULT_DIRECTORY = str(Path.home())


# ==================================================
# QUICK COMMAND INTERFACE
# ==================================================

class QuickCommandBar(QWidget):

    def __init__(self, window):
        super().__init__(window)

        self.window = window
        self.controller = window.command_controller

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)

        command_row = QHBoxLayout()

        label = QLabel("Quick command")
        label.setObjectName("heading")

        self.command = QLineEdit()

        self.command.setObjectName(
            "quickCommandInput"
        )

        self.command.setPlaceholderText(
            "Enter a one-off command..."
        )

        self.command.setMaxLength(
            MAX_COMMAND_LENGTH
        )

        self.command.setClearButtonEnabled(True)

        self.run_button = QPushButton("Run")

        self.run_button.setObjectName("primary")

        self.run_button.setToolTip(
            "Execute a one-off command"
        )

        command_row.addWidget(label)
        command_row.addWidget(self.command, 1)
        command_row.addWidget(self.run_button)

        root.addLayout(command_row)

        directory_row = QHBoxLayout()

        directory_label = QLabel("Working directory:")

        directory_label.setObjectName("subtitle")

        self.directory = QLineEdit()

        self.directory.setMaxLength(
            MAX_DIRECTORY_LENGTH
        )

        self.directory.setPlaceholderText(
            "Optional - defaults to home directory"
        )

        self.directory.setClearButtonEnabled(True)

        self.browse_button = QPushButton("Browse")

        directory_row.addWidget(directory_label)
        directory_row.addWidget(self.directory, 1)
        directory_row.addWidget(self.browse_button)

        root.addLayout(directory_row)

        self.command.textChanged.connect(
            self.update_controls
        )

        self.command.returnPressed.connect(
            self.execute
        )

        self.run_button.clicked.connect(
            self.execute
        )

        self.browse_button.clicked.connect(
            self.browse_directory
        )

        self.controller.process.stateChanged.connect(
            self.update_controls
        )

        self.update_controls()

    def update_controls(self, *_args):
        busy = self.controller.busy()

        self.run_button.setEnabled(
            bool(self.command.text().strip())
            and not busy
        )

        self.command.setEnabled(not busy)
        self.directory.setEnabled(not busy)
        self.browse_button.setEnabled(not busy)

    def browse_directory(self):
        directory = QFileDialog.getExistingDirectory(
            self,
            "Select working directory",
            self.directory.text() or DEFAULT_DIRECTORY
        )

        if directory:
            self.directory.setText(directory)

    def execute(self):
        if self.controller.busy():
            return

        command = self.command.text().strip()

        if not command:
            return

        record = {
            "name": QUICK_COMMAND_NAME,
            "command": command,
            "working_directory": self.directory.text(),
            "variable_config": "{}",
        }

        self.controller.execute_record(record)

        self.update_controls()
