import os
import shutil
import shlex
import subprocess
from pathlib import Path

from PyQt6.QtWidgets import (
    QPushButton,
    QMessageBox,
    QDialog,
)

from archon_variable_config import (
    configuration_from_record,
)

from archon_variables import (
    VariableDialog,
    extract_variables,
    resolve_arguments,
)

# ==================================================
# CONFIGURATION
# ==================================================

TERMINAL_PROGRAM = "qterminal"
TERMINAL_TITLE = "BlueCore Archon - Terminal"
DEFAULT_DIRECTORY = str(Path.home())
HOLD_TERMINAL_OPEN = False

# Interactive terminal is separate from the
# existing embedded QProcess execution.


def terminal_available():
    return shutil.which(TERMINAL_PROGRAM) is not None


def terminal_arguments(directory):
    directory = os.path.abspath(
        os.path.expanduser(
            directory or DEFAULT_DIRECTORY
        )
    )

    if not os.path.isdir(directory):
        raise ValueError(
            f"Directory does not exist: {directory}"
        )

    executable = shutil.which(TERMINAL_PROGRAM)

    if executable is None:
        raise RuntimeError(
            f"{TERMINAL_PROGRAM} is not available."
        )

    arguments = [
        executable,
        "--workdir",
        directory,
    ]

    return arguments


def command_terminal_arguments(directory, command_args):
    if not command_args:
        raise ValueError("No command specified.")

    if not all(
        isinstance(arg, str) and "\x00" not in arg
        for arg in command_args
    ):
        raise ValueError("Invalid command arguments.")

    arguments = terminal_arguments(directory)

    arguments.extend([
        "--execute",
        shlex.join(command_args)
    ])

    return arguments


def open_terminal(directory="", command_args=None):
    if command_args is None:
        arguments = terminal_arguments(directory)
    else:
        arguments = command_terminal_arguments(
            directory, command_args
        )

    return subprocess.Popen(
        arguments,
        cwd=os.path.abspath(
            os.path.expanduser(
                directory or DEFAULT_DIRECTORY
            )
        ),
        start_new_session=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


class TerminalController:
    def __init__(self, controller):
        self.controller = controller
        self.window = controller.window
        self.button = None
        self.run_button = None
        self.processes = []

    def build_controls(self, layout):
        self.button = QPushButton("Open Terminal")

        self.button.setToolTip(
            "Open an interactive QTerminal session "
            "in the selected working directory."
        )

        self.button.clicked.connect(
            self.launch
        )

        layout.addWidget(self.button)

        self.run_button = QPushButton("Run in Terminal")

        self.run_button.setToolTip(
            "Execute the selected saved command "
            "inside QTerminal."
        )

        self.run_button.clicked.connect(
            self.run_selected
        )

        layout.addWidget(self.run_button)

        self.update_controls()

    def update_controls(self):
        if self.button is None:
            return

        available = terminal_available()

        self.button.setEnabled(available)

        if self.run_button is not None:
            self.run_button.setEnabled(
                available
                and self.controller.selected_command()
                is not None
            )

    def cleanup(self):
        self.processes = [
            process
            for process in self.processes
            if process.poll() is None
        ]

    def launch(self):
        directory = DEFAULT_DIRECTORY

        command = self.controller.selected_command()

        if command is not None:
            directory = (
                command["working_directory"]
                or DEFAULT_DIRECTORY
            )

        answer = QMessageBox.question(
            self.window,
            "Open interactive terminal",
            "Open a native terminal in:\n\n"
            + directory,
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            self.cleanup()

            process = open_terminal(directory)

            self.processes.append(process)

            self.window.log(
                "Interactive terminal opened."
            )

        except (OSError, ValueError, RuntimeError) as error:
            QMessageBox.warning(
                self.window,
                "Terminal error",
                str(error)
            )


    def run_selected(self):
        command = self.controller.selected_command()

        if command is None:
            return

        directory = (
            command["working_directory"]
            or DEFAULT_DIRECTORY
        )

        template = command["command"]

        try:
            variables = extract_variables(template)

            if variables:
                configuration = configuration_from_record(
                    command
                )

                if configuration:
                    dialog = VariableDialog(
                        self.window,
                        template,
                        configuration
                    )
                else:
                    dialog = VariableDialog(
                        self.window, template
                    )

                if dialog.exec() != QDialog.DialogCode.Accepted:
                    return

                arguments = resolve_arguments(
                    template, dialog.values
                )
            else:
                arguments = shlex.split(template)

            if not arguments:
                raise ValueError("No command specified.")

            preview = shlex.join(arguments)

            answer = QMessageBox.question(
                self.window,
                "Run in Terminal",
                "Execute the following command "
                "inside QTerminal?\\n\\n"
                + preview
                + "\\n\\nWorking directory:\\n"
                + directory,
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )

            if answer != QMessageBox.StandardButton.Yes:
                return

            self.cleanup()

            process = open_terminal(
                directory, arguments
            )

            self.processes.append(process)

            self.controller.monitor.append_output("\n")
            self.window.log(
                "Terminal command launched: "
                + command["name"]
            )

            self.window.log("$ " + preview)
            self.controller.monitor.append_output("\n")

        except (OSError, ValueError, RuntimeError) as error:
            QMessageBox.warning(
                self.window,
                "Terminal error",
                str(error)
            )
