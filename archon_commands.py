import os
import shlex
from pathlib import Path

from PyQt6.QtCore import Qt, QProcess
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QFormLayout, QLineEdit, QPlainTextEdit,
    QPushButton, QDialogButtonBox,
    QMessageBox, QFileDialog, QLabel,
    QAbstractItemView
)

# ==================================================
# CONFIGURATION
# ==================================================

EDITOR_WIDTH = 650
EDITOR_HEIGHT = 380
MAX_NAME_LENGTH = 100
DEFAULT_DIRECTORY = str(Path.home())
OUTPUT_ENCODING = "utf-8"

from archon_variable_config import (
    VariableConfigurationDialog,
    configuration_from_record,
    normalize_configuration,
    encode_configuration,
)

from archon_process import ProcessMonitor
from archon_terminal import TerminalController
from archon_history import HistoryController
from archon_variables import (
    VariableDialog,
    extract_variables,
    resolve_arguments,
)


def validate_command(name, command, directory):
    name = name.strip()
    command = command.strip()
    directory = directory.strip()

    if not name:
        raise ValueError("Command name cannot be empty.")

    if len(name) > MAX_NAME_LENGTH:
        raise ValueError("Command name is too long.")

    if not command:
        raise ValueError("Command cannot be empty.")

    arguments = shlex.split(command)

    if not arguments:
        raise ValueError("No executable specified.")

    extract_variables(command)

    if extract_variables(arguments[0]):
        raise ValueError(
            "Variables cannot replace the executable."
        )

    if directory:
        directory = os.path.abspath(
            os.path.expanduser(directory)
        )

        if not os.path.isdir(directory):
            raise ValueError("Working directory does not exist.")

    return name, command, directory


class CommandDialog(QDialog):
    def __init__(self, parent=None, record=None):
        super().__init__(parent)

        self.setWindowTitle(
            "Edit command" if record else "New command"
        )
        self.resize(EDITOR_WIDTH, EDITOR_HEIGHT)

        self.variable_configuration = (
            configuration_from_record(record)
        )

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.name = QLineEdit()
        self.name.setMaxLength(MAX_NAME_LENGTH)

        self.command = QLineEdit()
        self.command.setPlaceholderText(
            'Example: ls -lah "{directory}"'
        )

        self.description = QPlainTextEdit()
        self.description.setMaximumHeight(90)

        self.directory = QLineEdit()
        self.directory.setPlaceholderText(
            "Optional working directory"
        )

        browse = QPushButton("Browse")
        browse.clicked.connect(self.browse_directory)

        directory_layout = QHBoxLayout()
        directory_layout.addWidget(self.directory)
        directory_layout.addWidget(browse)

        form.addRow("Name:", self.name)
        form.addRow("Command:", self.command)
        form.addRow("Description:", self.description)
        form.addRow("Directory:", directory_layout)

        layout.addLayout(form)

        self.configure_variables_button = QPushButton(
            "Configure variables"
        )

        self.configure_variables_button.clicked.connect(
            self.configure_variables
        )

        self.variable_summary = QLabel()
        self.variable_summary.setWordWrap(True)
        self.variable_summary.setObjectName("subtitle")

        variable_layout = QHBoxLayout()

        variable_layout.addWidget(
            self.configure_variables_button
        )

        variable_layout.addWidget(
            self.variable_summary, 1
        )

        layout.addLayout(variable_layout)

        self.command.textChanged.connect(
            self.update_variable_summary
        )

        note = QLabel(
            "Use {variable_name} to create input fields. "
            'Example: ls -lah "{directory}". '
            "Commands run with your current user permissions. "
            "Shell pipelines and interactive terminal support "
            "are not enabled."
        )
        note.setWordWrap(True)
        note.setObjectName("subtitle")
        layout.addWidget(note)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.validate)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

        if record:
            self.name.setText(record["name"])
            self.command.setText(record["command"])
            self.description.setPlainText(
                record["description"] or ""
            )
            self.directory.setText(
                record["working_directory"] or ""
            )

        self.update_variable_summary()

    def update_variable_summary(self, *_args):
        try:
            variables = extract_variables(
                self.command.text()
            )
        except ValueError:
            variables = []

        self.configure_variables_button.setEnabled(
            bool(variables)
        )

        configured = sum(
            name in self.variable_configuration
            for name in variables
        )

        self.variable_summary.setText(
            f"{len(variables)} variable(s), "
            f"{configured} configured"
        )

    def configure_variables(self):
        command = self.command.text()

        try:
            if not extract_variables(command):
                return

            dialog = VariableConfigurationDialog(
                self,
                command,
                self.variable_configuration
            )

            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.variable_configuration = (
                    dialog.configuration
                )

                self.update_variable_summary()

        except ValueError as error:
            QMessageBox.warning(
                self,
                "Variable configuration",
                str(error)
            )

    def browse_directory(self):
        directory = QFileDialog.getExistingDirectory(
            self,
            "Select working directory",
            self.directory.text() or DEFAULT_DIRECTORY
        )

        if directory:
            self.directory.setText(directory)

    def validate(self):
        try:
            self.values = validate_command(
                self.name.text(),
                self.command.text(),
                self.directory.text()
            )

            self.variable_configuration = (
                normalize_configuration(
                    self.values[1],
                    self.variable_configuration
                )
            )

            encode_configuration(
                self.values[1],
                self.variable_configuration
            )

        except ValueError as error:
            QMessageBox.warning(
                self, "Invalid command", str(error)
            )
            return

        self.accept()

    def result_values(self):
        name, command, directory = self.values

        return (
            name,
            command,
            self.description.toPlainText().strip(),
            directory
        )


class CommandController:
    def __init__(self, window):
        self.window = window
        self.db = window.db
        self.process = QProcess(window)
        self.process.setProcessChannelMode(
            QProcess.ProcessChannelMode.MergedChannels
        )

        self.process.readyReadStandardOutput.connect(
            self.read_output
        )
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.failed)
        self.process.started.connect(
            self.process.closeWriteChannel
        )

        self.buttons = []
        self.monitor = ProcessMonitor(self)
        self.terminal = TerminalController(self)
        self.history = HistoryController(self)
        self.original_monitor = self.monitor
        self.original_history = self.history

    def build_toolbar(self, layout):
        toolbar = QHBoxLayout()

        actions = [
            ("+ Add command", self.add_command),
            ("Edit", self.edit_command),
            ("Duplicate", self.duplicate_command),
            ("Delete", self.delete_command),
            ("Run", self.run_command),
        ]

        for label, callback in actions:
            button = QPushButton(label)
            button.clicked.connect(callback)

            if label in ("+ Add command", "Run"):
                button.setObjectName("primary")

            toolbar.addWidget(button)
            self.buttons.append(button)

        toolbar.addStretch()
        layout.addLayout(toolbar)

        process_toolbar = QHBoxLayout()
        self.terminal.build_controls(process_toolbar)
        self.history.build_controls(process_toolbar)
        process_toolbar.addStretch()
        layout.addLayout(process_toolbar)

        self.window.command_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.window.command_table.itemSelectionChanged.connect(
            self.update_controls
        )

        self.window.command_table.cellDoubleClicked.connect(
            lambda *_: self.edit_command()
        )

        self.update_controls()

    def selected_command(self):
        row = self.window.command_table.currentRow()

        if row < 0:
            return None

        item = self.window.command_table.item(row, 0)

        if item is None or not item.isSelected():
            return None

        command_id = item.data(Qt.ItemDataRole.UserRole)

        if command_id is None:
            return None

        return self.db.get_command(command_id)

    def busy(self):
        return (
            self.process.state()
            != QProcess.ProcessState.NotRunning
        )

    def update_controls(self):
        if not self.buttons:
            return

        profile = self.window.selected_profile()
        command = self.selected_command()

        self.buttons[0].setEnabled(profile is not None)

        for button in self.buttons[1:4]:
            button.setEnabled(command is not None)

        self.buttons[4].setEnabled(
            command is not None and not self.busy()
        )

        if hasattr(self, "terminal"):
            self.terminal.update_controls()

        view = getattr(self.window, "command_button_view", None)
        if view is not None:
            view.update_controls()

        favorites = getattr(self.window, "favorites", None)
        if favorites is not None:
            favorites.update_controls()

    def refresh(self, command_id=None):
        self.window.profile_changed()

        if command_id is not None:
            table = self.window.command_table

            for row in range(table.rowCount()):
                item = table.item(row, 0)

                if item.data(
                    Qt.ItemDataRole.UserRole
                ) == command_id:
                    table.selectRow(row)
                    break

        self.update_controls()

    def add_command(self):
        profile = self.window.selected_profile()

        if not profile:
            return

        dialog = CommandDialog(self.window)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        try:
            command_id = self.db.create_command(
                profile[0],
                *dialog.result_values(),
                variable_config=getattr(
                    dialog,
                    "variable_configuration",
                    None
                )
            )
            self.refresh(command_id)
            self.window.log("Command created.")
        except Exception as error:
            self.window.show_error(error)

    def edit_command(self):
        record = self.selected_command()

        if record is None:
            return

        dialog = CommandDialog(self.window, record)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        try:
            self.db.update_command(
                record["id"],
                *dialog.result_values(),
                variable_config=getattr(
                    dialog,
                    "variable_configuration",
                    None
                )
            )
            self.refresh(record["id"])
            self.window.log("Command updated.")
        except Exception as error:
            self.window.show_error(error)

    def duplicate_command(self):
        record = self.selected_command()

        if record is None:
            return

        try:
            command_id = self.db.create_command(
                record["profile_id"],
                (record["name"][:95] + " Copy"),
                record["command"],
                record["description"],
                record["working_directory"],
                variable_config=configuration_from_record(
                    record
                )
            )
            self.refresh(command_id)
            self.window.log("Command duplicated.")
        except Exception as error:
            self.window.show_error(error)

    def delete_command(self):
        record = self.selected_command()

        if record is None:
            return

        answer = QMessageBox.question(
            self.window,
            "Delete command",
            f"Delete '{record['name']}'?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            self.db.delete_command(record["id"])
            self.refresh()
            self.window.log("Command deleted.")
        except Exception as error:
            self.window.show_error(error)

    def run_command(self):
        record = self.selected_command()

        if record is None or self.busy():
            return

        self.execute_record(record)

    def execute_record(self, record):
        if record is None or self.busy():
            return

        try:
            _, command, directory = validate_command(
                record["name"],
                record["command"],
                record["working_directory"] or ""
            )
            variables = extract_variables(command)

            if variables:
                configuration = configuration_from_record(
                    record
                )

                if configuration:
                    dialog = VariableDialog(
                        self.window,
                        command,
                        configuration
                    )
                else:
                    dialog = VariableDialog(
                        self.window, command
                    )

                if dialog.exec() != QDialog.DialogCode.Accepted:
                    return

                arguments = resolve_arguments(
                    command, dialog.values
                )

                command = shlex.join(arguments)

            else:
                arguments = shlex.split(command)

        except ValueError as error:
            self.window.show_error(error)
            return

        answer = QMessageBox.question(
            self.window,
            "Execute command",
            f"Execute the following command?\n\n{command}",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        if self.busy():
            return

        self.window.log(f"Executing: {record['name']}")
        self.window.output.appendPlainText(f"$ {command}")

        self.process.setWorkingDirectory(
            directory or DEFAULT_DIRECTORY
        )
        self.monitor.prepare()
        self.monitor.append_output('\n')
        self.history.begin(
            record["name"],
            shlex.join(arguments),
            self.process.workingDirectory()
        )
        self.process.start(arguments[0], arguments[1:])
        self.update_controls()

    def read_output(self):
        self.original_monitor.read_output()

    def finished(self, exit_code, exit_status):
        self.original_history.complete(
            exit_code, exit_status
        )
        self.original_monitor.complete(
            exit_code, exit_status
        )

    def failed(self, error):
        self.original_history.failed(error)
        self.original_monitor.failed(error)

    def shutdown(self):
        tabs = getattr(self.window, 'terminal_tabs', None)
        if tabs is not None:
            tabs.shutdown()
        else:
            self.monitor.shutdown()
            self.history.shutdown()
