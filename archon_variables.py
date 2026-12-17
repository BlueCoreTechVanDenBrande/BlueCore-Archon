import re
import shlex
from pathlib import Path

from archon_variable_types import TypedVariableInput
from archon_variable_config import normalize_configuration

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLineEdit,
    QLabel,
    QPushButton,
    QDialogButtonBox,
    QFileDialog,
    QMessageBox,
    QPlainTextEdit,
)

# ==================================================
# CONFIGURATION
# ==================================================

DIALOG_WIDTH = 800
DIALOG_HEIGHT = 320
MAX_VARIABLES = 30
MAX_VALUE_LENGTH = 8192

VARIABLE_PATTERN = re.compile(
    r"\{([A-Za-z_][A-Za-z0-9_]*)\}"
)


def extract_variables(command):
    variables = list(
        dict.fromkeys(
            VARIABLE_PATTERN.findall(command)
        )
    )

    if len(variables) > MAX_VARIABLES:
        raise ValueError(
            f"Maximum {MAX_VARIABLES} variables allowed."
        )

    return variables


def variable_label(name):
    return name.replace("_", " ").capitalize()


def resolve_arguments(command, values):
    required = extract_variables(command)

    for name in required:
        if name not in values:
            raise ValueError(
                f"Missing value: {name}"
            )

        value = values[name]

        if not isinstance(value, str):
            raise ValueError(
                f"Invalid value: {name}"
            )

        if not value.strip():
            raise ValueError(
                f"Value cannot be empty: {name}"
            )

        if len(value) > MAX_VALUE_LENGTH:
            raise ValueError(
                f"Value too long: {name}"
            )

        if "\x00" in value:
            raise ValueError(
                f"Invalid character in: {name}"
            )

    arguments = shlex.split(command)

    if not arguments:
        raise ValueError("No executable specified.")

    if VARIABLE_PATTERN.search(arguments[0]):
        raise ValueError(
            "Variables cannot replace the executable."
        )

    return [
        VARIABLE_PATTERN.sub(
            lambda match: values[match.group(1)],
            argument
        )
        for argument in arguments
    ]


def resolved_preview(command, values):
    return shlex.join(
        resolve_arguments(command, values)
    )


class VariableDialog(QDialog):
    def __init__(
        self, parent, command, configuration=None
    ):
        super().__init__(parent)

        configuration = normalize_configuration(
            command,
            configuration or {}
        )

        self.command = command
        self.variables = extract_variables(command)
        self.fields = {}
        self.typed_fields = {}
        self.values = {}

        self.setWindowTitle("Command variables")
        self.resize(DIALOG_WIDTH, DIALOG_HEIGHT)

        layout = QVBoxLayout(self)

        heading = QLabel("Enter command parameters")
        heading.setObjectName("heading")
        layout.addWidget(heading)

        template = QLabel(command)
        template.setWordWrap(True)
        template.setTextFormat(Qt.TextFormat.PlainText)
        template.setObjectName("subtitle")
        layout.addWidget(template)

        form = QFormLayout()

        for name in self.variables:
            field = QLineEdit()
            field.setMaxLength(MAX_VALUE_LENGTH)
            field.setPlaceholderText(
                f"Enter {variable_label(name).lower()}"
            )

            self.fields[name] = field

            typed = TypedVariableInput(field, self)

            self.typed_fields[name] = typed

            saved = configuration.get(name, {})

            if saved.get("type") == "Dropdown":
                typed.set_options(saved["options"])

            typed.set_type(
                saved.get("type", "Text")
            )

            typed.changed.connect(
                self.update_preview
            )

            form.addRow(
                variable_label(name) + ":",
                typed
            )

        layout.addLayout(form)

        preview_label = QLabel("Resolved command")
        preview_label.setObjectName("heading")
        layout.addWidget(preview_label)

        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setMaximumHeight(100)
        layout.addWidget(self.preview)

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )

        self.execute_button = self.buttons.button(
            QDialogButtonBox.StandardButton.Ok
        )

        self.execute_button.setText("Continue")
        self.execute_button.setObjectName("primary")

        self.buttons.accepted.connect(self.validate)
        self.buttons.rejected.connect(self.reject)

        layout.addWidget(self.buttons)

        self.update_preview()

        if self.variables:
            self.fields[self.variables[0]].setFocus()

    def current_values(self):
        values = {}

        for name, field in self.typed_fields.items():
            try:
                values[name] = field.value()

            except ValueError as error:
                raise ValueError(
                    f"{variable_label(name)}: {error}"
                ) from error

        return values

    def browse_file(self, name):
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Select file",
            str(Path.home())
        )

        if filename:
            self.fields[name].setText(filename)

    def browse_folder(self, name):
        directory = QFileDialog.getExistingDirectory(
            self,
            "Select folder",
            str(Path.home())
        )

        if directory:
            self.fields[name].setText(directory)

    def update_preview(self, *_args):
        try:
            preview = resolved_preview(
                self.command,
                self.current_values()
            )

            self.preview.setPlainText(preview)
            self.execute_button.setEnabled(True)

        except ValueError as error:
            self.preview.setPlainText(str(error))
            self.execute_button.setEnabled(False)

    def validate(self):
        try:
            values = self.current_values()

            resolve_arguments(
                self.command, values
            )

            self.values = values

        except ValueError as error:
            QMessageBox.warning(
                self,
                "Invalid parameters",
                str(error)
            )
            return

        self.accept()
