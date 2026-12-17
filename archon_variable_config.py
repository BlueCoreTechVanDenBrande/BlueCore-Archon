import json

from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QComboBox,
    QPlainTextEdit,
    QLabel,
    QWidget,
    QScrollArea,
    QDialogButtonBox,
    QMessageBox,
)

from archon_variable_types import (
    VARIABLE_TYPES,
    DEFAULT_TYPE,
    parse_options,
)


# ==================================================
# CONFIGURATION
# ==================================================

CONFIG_DIALOG_WIDTH = 720
CONFIG_DIALOG_HEIGHT = 480
MAX_CONFIG_LENGTH = 1048576


# ==================================================
# CONFIGURATION VALIDATION
# ==================================================

def normalize_configuration(command, configuration):
    from archon_variables import extract_variables

    if not isinstance(configuration, dict):
        raise ValueError("Invalid variable configuration.")

    result = {}

    for name in extract_variables(command):
        entry = configuration.get(name, {})

        if not isinstance(entry, dict):
            raise ValueError(
                f"Invalid configuration for {name}."
            )

        kind = entry.get("type", DEFAULT_TYPE)

        if kind not in VARIABLE_TYPES:
            raise ValueError(
                f"Invalid variable type for {name}."
            )

        options = []

        if kind == "Dropdown":
            raw = entry.get("options", [])

            if not isinstance(raw, list):
                raise ValueError(
                    f"Invalid options for {name}."
                )

            if not all(
                isinstance(value, str)
                and "\n" not in value
                and "\r" not in value
                for value in raw
            ):
                raise ValueError(
                    f"Invalid options for {name}."
                )

            options = parse_options("\n".join(raw))

        if kind != DEFAULT_TYPE:
            result[name] = {
                "type": kind,
                "options": options,
            }

    return result


def encode_configuration(command, configuration):
    result = normalize_configuration(
        command, configuration
    )

    encoded = json.dumps(
        result,
        ensure_ascii=False,
        separators=(",", ":")
    )

    if len(encoded.encode("utf-8")) > MAX_CONFIG_LENGTH:
        raise ValueError(
            "Variable configuration is too large."
        )

    return encoded


def decode_configuration(command, encoded):
    if not encoded:
        return {}

    if not isinstance(encoded, str):
        raise ValueError("Invalid saved configuration.")

    if len(encoded.encode("utf-8")) > MAX_CONFIG_LENGTH:
        raise ValueError(
            "Saved configuration is too large."
        )

    try:
        configuration = json.loads(encoded)
    except json.JSONDecodeError as error:
        raise ValueError(
            "Invalid saved variable configuration."
        ) from error

    return normalize_configuration(
        command, configuration
    )


def configuration_from_record(record):
    if record is None:
        return {}

    try:
        encoded = record["variable_config"]
    except (KeyError, IndexError):
        return {}

    return decode_configuration(
        record["command"],
        encoded
    )


# ==================================================
# CONFIGURATION EDITOR
# ==================================================

class VariableConfigurationDialog(QDialog):

    def __init__(
        self,
        parent,
        command,
        configuration=None
    ):
        super().__init__(parent)

        from archon_variables import (
            extract_variables,
            variable_label,
        )

        self.command = command
        self.configuration = {}
        self.rows = {}

        configuration = normalize_configuration(
            command,
            configuration or {}
        )

        self.setWindowTitle("Configure variables")

        self.resize(
            CONFIG_DIALOG_WIDTH,
            CONFIG_DIALOG_HEIGHT
        )

        root = QVBoxLayout(self)

        heading = QLabel("Variable configuration")
        heading.setObjectName("heading")
        root.addWidget(heading)

        note = QLabel(
            "Choose the default input type for each "
            "variable. Dropdown options use one value "
            "per line. Input values themselves are "
            "not saved."
        )

        note.setWordWrap(True)
        note.setObjectName("subtitle")
        root.addWidget(note)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        content = QWidget()
        form = QFormLayout(content)

        for name in extract_variables(command):
            saved = configuration.get(name, {})

            container = QWidget()
            layout = QVBoxLayout(container)
            layout.setContentsMargins(0, 0, 0, 8)

            kind = QComboBox()
            kind.addItems(VARIABLE_TYPES)

            kind.setCurrentText(
                saved.get("type", DEFAULT_TYPE)
            )

            options = QPlainTextEdit()

            options.setPlaceholderText(
                "One dropdown option per line"
            )

            options.setMaximumHeight(110)

            options.setPlainText(
                "\n".join(saved.get("options", []))
            )

            options.setVisible(
                kind.currentText() == "Dropdown"
            )

            kind.currentTextChanged.connect(
                lambda value, editor=options:
                    editor.setVisible(
                        value == "Dropdown"
                    )
            )

            layout.addWidget(kind)
            layout.addWidget(options)

            self.rows[name] = (kind, options)

            form.addRow(
                variable_label(name) + ":",
                container
            )

        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.validate)
        buttons.rejected.connect(self.reject)

        root.addWidget(buttons)

    def current_configuration(self):
        result = {}

        for name, (kind, options) in self.rows.items():
            selected = kind.currentText()

            if selected == DEFAULT_TYPE:
                continue

            result[name] = {
                "type": selected,
                "options": (
                    parse_options(options.toPlainText())
                    if selected == "Dropdown"
                    else []
                ),
            }

        return normalize_configuration(
            self.command,
            result
        )

    def validate(self):
        try:
            self.configuration = (
                self.current_configuration()
            )

            encode_configuration(
                self.command,
                self.configuration
            )

        except ValueError as error:
            QMessageBox.warning(
                self,
                "Invalid configuration",
                str(error)
            )
            return

        self.accept()
