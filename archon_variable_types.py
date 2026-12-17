import re

from decimal import Decimal, InvalidOperation
from pathlib import Path

from PyQt6.QtCore import pyqtSignal

from PyQt6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QLineEdit,
    QComboBox,
    QCheckBox,
    QPushButton,
    QInputDialog,
    QFileDialog,
)


# ==================================================
# CONFIGURATION
# ==================================================

VARIABLE_TYPES = (
    "Text",
    "File",
    "Folder",
    "Integer",
    "Decimal",
    "Dropdown",
    "Boolean",
)

DEFAULT_TYPE = "Text"

MAX_VALUE_LENGTH = 8192
MAX_OPTIONS = 100

TRUE_VALUE = "true"
FALSE_VALUE = "false"

INTEGER_PATTERN = re.compile(r"[+-]?[0-9]+")
DECIMAL_PATTERN = re.compile(
    r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)"
)


# ==================================================
# VALUE VALIDATION
# ==================================================

def validate_typed_value(kind, value, options=()):
    if kind not in VARIABLE_TYPES:
        raise ValueError("Unknown variable type.")

    if not isinstance(value, str):
        raise ValueError("Invalid variable value.")

    if not value.strip():
        raise ValueError("Value cannot be empty.")

    if len(value) > MAX_VALUE_LENGTH:
        raise ValueError("Value is too long.")

    if "\x00" in value:
        raise ValueError("Invalid character in value.")

    if kind == "Integer":
        if INTEGER_PATTERN.fullmatch(value) is None:
            raise ValueError("Enter a valid integer.")

    elif kind == "Decimal":
        if DECIMAL_PATTERN.fullmatch(value) is None:
            raise ValueError("Enter a valid decimal number.")

        try:
            number = Decimal(value)

            if not number.is_finite():
                raise ValueError("Number must be finite.")

        except InvalidOperation:
            raise ValueError("Invalid decimal number.")

    elif kind == "File":
        try:
            valid = Path(value).expanduser().is_file()
        except (OSError, ValueError):
            valid = False

        if not valid:
            raise ValueError("Selected file does not exist.")

        value = str(Path(value).expanduser().absolute())

    elif kind == "Folder":
        try:
            valid = Path(value).expanduser().is_dir()
        except (OSError, ValueError):
            valid = False

        if not valid:
            raise ValueError("Selected folder does not exist.")

        value = str(Path(value).expanduser().absolute())

    elif kind == "Dropdown":
        if value not in options:
            raise ValueError("Select a configured option.")

    elif kind == "Boolean":
        if value not in (TRUE_VALUE, FALSE_VALUE):
            raise ValueError("Invalid Boolean value.")

    return value


def parse_options(text):
    options = list(dict.fromkeys(
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ))

    if not options:
        raise ValueError("At least one option is required.")

    if len(options) > MAX_OPTIONS:
        raise ValueError(
            f"Maximum {MAX_OPTIONS} options allowed."
        )

    for option in options:
        if len(option) > MAX_VALUE_LENGTH:
            raise ValueError("An option is too long.")

        if "\x00" in option:
            raise ValueError("Invalid character in option.")

    return options


# ==================================================
# VARIABLE INPUT WIDGET
# ==================================================

class TypedVariableInput(QWidget):

    changed = pyqtSignal()

    def __init__(self, field, parent=None):
        super().__init__(parent)

        self.field = field
        self.options = []

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)

        self.kind = QComboBox()
        self.kind.addItems(VARIABLE_TYPES)
        self.kind.setMinimumWidth(90)

        self.dropdown = QComboBox()
        self.dropdown.setMinimumWidth(100)

        self.checkbox = QCheckBox("Enabled")

        self.file_button = QPushButton("File")
        self.folder_button = QPushButton("Folder")
        self.options_button = QPushButton("Options")

        root.addWidget(self.kind)
        root.addWidget(self.field, 1)
        root.addWidget(self.dropdown, 1)
        root.addWidget(self.checkbox, 1)
        root.addWidget(self.file_button)
        root.addWidget(self.folder_button)
        root.addWidget(self.options_button)

        self.kind.currentTextChanged.connect(
            self.update_type
        )

        self.field.textChanged.connect(
            self.emit_changed
        )

        self.dropdown.currentTextChanged.connect(
            self.emit_changed
        )

        self.checkbox.toggled.connect(
            self.emit_changed
        )

        self.file_button.clicked.connect(
            self.browse_file
        )

        self.folder_button.clicked.connect(
            self.browse_folder
        )

        self.options_button.clicked.connect(
            self.configure_options
        )

        self.update_type(DEFAULT_TYPE)

    def emit_changed(self, *_args):
        self.changed.emit()

    def current_type(self):
        return self.kind.currentText()

    def set_type(self, kind):
        if kind not in VARIABLE_TYPES:
            raise ValueError("Unknown variable type.")

        self.kind.setCurrentText(kind)

    def update_type(self, kind):
        text_visible = kind not in (
            "Dropdown",
            "Boolean"
        )

        self.field.setVisible(text_visible)

        self.dropdown.setVisible(
            kind == "Dropdown"
        )

        self.checkbox.setVisible(
            kind == "Boolean"
        )

        self.file_button.setVisible(
            kind in ("Text", "File")
        )

        self.folder_button.setVisible(
            kind in ("Text", "Folder")
        )

        self.options_button.setVisible(
            kind == "Dropdown"
        )

        placeholders = {
            "Text": "Enter value",
            "File": "Select existing file",
            "Folder": "Select existing folder",
            "Integer": "Example: 10",
            "Decimal": "Example: 2.5",
        }

        self.field.setPlaceholderText(
            placeholders.get(kind, "")
        )

        self.changed.emit()

    def browse_file(self):
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Select file",
            str(Path.home())
        )

        if filename:
            self.field.setText(filename)

    def browse_folder(self):
        directory = QFileDialog.getExistingDirectory(
            self,
            "Select folder",
            str(Path.home())
        )

        if directory:
            self.field.setText(directory)

    def set_options(self, options):
        validated = parse_options(
            "\n".join(options)
        )

        previous = self.dropdown.currentText()

        self.options = validated

        blocked = self.dropdown.blockSignals(True)

        try:
            self.dropdown.clear()
            self.dropdown.addItems(validated)

            if previous in validated:
                self.dropdown.setCurrentText(previous)

        finally:
            self.dropdown.blockSignals(blocked)

        self.changed.emit()

    def configure_options(self):
        text, accepted = QInputDialog.getMultiLineText(
            self,
            "Dropdown options",
            "Enter one option per line:",
            "\n".join(self.options)
        )

        if not accepted:
            return

        try:
            self.set_options(parse_options(text))

        except ValueError as error:
            from PyQt6.QtWidgets import QMessageBox

            QMessageBox.warning(
                self,
                "Invalid options",
                str(error)
            )

    def value(self):
        kind = self.current_type()

        if kind == "Dropdown":
            value = self.dropdown.currentText()

        elif kind == "Boolean":
            value = (
                TRUE_VALUE
                if self.checkbox.isChecked()
                else FALSE_VALUE
            )

        else:
            value = self.field.text()

        return validate_typed_value(
            kind,
            value,
            self.options
        )
