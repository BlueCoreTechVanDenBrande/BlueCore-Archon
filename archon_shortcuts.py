import json

from PyQt6.QtCore import Qt, QSettings
from PyQt6.QtGui import QShortcut, QKeySequence
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QPushButton,
    QKeySequenceEdit,
    QMessageBox,
    QScrollArea,
    QWidget,
)


# ==================================================
# CONFIGURATION
# ==================================================

SETTINGS_ORGANIZATION = "BlueCore"
SETTINGS_APPLICATION = "Archon"
SETTINGS_KEY = "interface/keyboard_shortcuts"

WINDOW_WIDTH = 650
WINDOW_HEIGHT = 520

DEFAULT_SHORTCUTS = {
    "profile_search": "Ctrl+Shift+F",
    "quick_command": "Ctrl+L",
    "copy_output": "Ctrl+Shift+C",
    "save_output": "Ctrl+Shift+S",
    "clear_output": "Ctrl+Shift+K",
    "workflows": "Ctrl+Shift+W",
    "shortcuts": "Ctrl+Shift+P",
}

ACTION_LABELS = {
    "profile_search": "Focus profile search",
    "quick_command": "Focus quick command",
    "copy_output": "Copy terminal output",
    "save_output": "Save terminal output",
    "clear_output": "Clear terminal output",
    "workflows": "Open maintenance workflows",
    "shortcuts": "Keyboard shortcut settings",
}

RESERVED_SHORTCUTS = {
    "Ctrl+A",
    "Ctrl+C",
    "Ctrl+V",
    "Ctrl+X",
    "Ctrl+Z",
    "Ctrl+Y",
    "Ctrl+S",
    "Ctrl+Q",
    "Ctrl+W",
    "Alt+F4",
    "Tab",
    "Shift+Tab",
    "Esc",
    "Return",
    "Enter",
    "Backspace",
    "Del",
    "Space",
}


# ==================================================
# SHORTCUT VALIDATION
# ==================================================

def normalize_shortcut(value):
    if not isinstance(value, str):
        raise ValueError("Shortcut must be text.")

    value = value.strip()

    if not value:
        return ""

    sequence = QKeySequence.fromString(
        value,
        QKeySequence.SequenceFormat.PortableText
    )

    normalized = sequence.toString(
        QKeySequence.SequenceFormat.PortableText
    )

    if not normalized or sequence.count() != 1:
        raise ValueError(
            "Use a single keyboard combination."
        )

    if sequence[0].key() == Qt.Key.Key_unknown:
        raise ValueError("Invalid keyboard combination.")

    modifiers = sequence[0].keyboardModifiers()

    allowed_modifiers = (
        Qt.KeyboardModifier.ControlModifier
        | Qt.KeyboardModifier.AltModifier
        | Qt.KeyboardModifier.MetaModifier
    )

    if not modifiers & allowed_modifiers:
        raise ValueError(
            "Include Ctrl, Alt or Meta in the shortcut."
        )

    if normalized in RESERVED_SHORTCUTS:
        raise ValueError(
            f"{normalized} is reserved for standard controls."
        )

    return normalized


def validate_shortcuts(values):
    if not isinstance(values, dict):
        raise ValueError("Invalid shortcut configuration.")

    if set(values) != set(DEFAULT_SHORTCUTS):
        raise ValueError("Invalid shortcut action list.")

    result = {}
    occupied = {}

    for action in DEFAULT_SHORTCUTS:
        sequence = normalize_shortcut(values[action])

        if sequence and sequence in occupied:
            raise ValueError(
                f"{sequence} is assigned to both "
                f"{ACTION_LABELS[occupied[sequence]]} and "
                f"{ACTION_LABELS[action]}."
            )

        if sequence:
            occupied[sequence] = action

        result[action] = sequence

    return result


# ==================================================
# PERSISTENT SETTINGS
# ==================================================

class ShortcutSettings:

    def __init__(self, store=None):
        self.store = (
            store if store is not None
            else QSettings(
                SETTINGS_ORGANIZATION,
                SETTINGS_APPLICATION
            )
        )

    def load(self):
        raw = self.store.value(SETTINGS_KEY, "")

        if not raw:
            return dict(DEFAULT_SHORTCUTS)

        try:
            stored = json.loads(raw)

            if not isinstance(stored, dict):
                raise ValueError("Invalid stored shortcuts.")

            merged = dict(DEFAULT_SHORTCUTS)

            for action in DEFAULT_SHORTCUTS:
                if action in stored:
                    merged[action] = stored[action]

            return validate_shortcuts(merged)

        except (ValueError, TypeError):
            return dict(DEFAULT_SHORTCUTS)

    def save(self, values):
        validated = validate_shortcuts(values)

        existed = self.store.contains(SETTINGS_KEY)
        previous = self.store.value(SETTINGS_KEY)

        self.store.setValue(
            SETTINGS_KEY,
            json.dumps(validated, sort_keys=True)
        )

        self.store.sync()

        if self.store.status() != QSettings.Status.NoError:
            if existed:
                self.store.setValue(
                    SETTINGS_KEY,
                    previous
                )
            else:
                self.store.remove(SETTINGS_KEY)

            self.store.sync()

            raise OSError(
                "Unable to save keyboard shortcuts."
            )

        return validated


# ==================================================
# SHORTCUT SETTINGS WINDOW
# ==================================================

class ShortcutDialog(QDialog):

    def __init__(self, parent, controller):
        super().__init__(parent)

        self.controller = controller
        self.editors = {}

        self.setWindowTitle(
            "BlueCore Archon - Keyboard Shortcuts"
        )

        self.resize(WINDOW_WIDTH, WINDOW_HEIGHT)

        root = QVBoxLayout(self)

        heading = QLabel("Keyboard shortcuts")
        heading.setObjectName("heading")

        root.addWidget(heading)

        description = QLabel(
            "Select a shortcut field and press your "
            "preferred keyboard combination. "
            "Clear a field to disable its shortcut."
        )

        description.setWordWrap(True)
        root.addWidget(description)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        content = QWidget()
        fields = QFormLayout(content)

        for action, label in ACTION_LABELS.items():
            editor = QKeySequenceEdit()

            editor.setMaximumSequenceLength(1)

            editor.setKeySequence(
                QKeySequence.fromString(
                    controller.values[action],
                    QKeySequence.SequenceFormat.PortableText
                )
            )

            self.editors[action] = editor

            clear_button = QPushButton("Clear")

            clear_button.clicked.connect(
                lambda checked=False, e=editor: e.clear()
            )

            row = QHBoxLayout()
            row.addWidget(editor, 1)
            row.addWidget(clear_button)

            fields.addRow(label, row)

        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        self.status = QLabel("")
        self.status.setWordWrap(True)

        root.addWidget(self.status)

        controls = QHBoxLayout()

        self.defaults_button = QPushButton(
            "Restore defaults"
        )

        self.save_button = QPushButton("Save shortcuts")
        self.save_button.setObjectName("primary")

        self.cancel_button = QPushButton("Cancel")

        controls.addWidget(self.defaults_button)
        controls.addStretch()
        controls.addWidget(self.save_button)
        controls.addWidget(self.cancel_button)

        root.addLayout(controls)

        self.defaults_button.clicked.connect(
            self.restore_defaults
        )

        self.save_button.clicked.connect(self.save)
        self.cancel_button.clicked.connect(self.reject)

    def values(self):
        return {
            action: editor.keySequence().toString(
                QKeySequence.SequenceFormat.PortableText
            )
            for action, editor in self.editors.items()
        }

    def restore_defaults(self):
        for action, value in DEFAULT_SHORTCUTS.items():
            self.editors[action].setKeySequence(
                QKeySequence.fromString(
                    value,
                    QKeySequence.SequenceFormat.PortableText
                )
            )

        self.status.setText(
            "Defaults restored. Save to apply."
        )

    def save(self):
        try:
            self.controller.apply(self.values())

        except (ValueError, OSError) as error:
            self.status.setText(str(error))
            return

        self.accept()


# ==================================================
# MAIN WINDOW CONTROLLER
# ==================================================

class ShortcutController:

    def __init__(self, window, settings=None):
        self.window = window

        self.settings = (
            settings if settings is not None
            else ShortcutSettings()
        )

        self.values = self.settings.load()
        self.bindings = {}
        self.dialog_open = False

        self.actions = {
            "profile_search": self.focus_profile_search,
            "quick_command": self.focus_quick_command,
            "copy_output": self.copy_output,
            "save_output": self.save_output,
            "clear_output": self.clear_output,
            "workflows": self.open_workflows,
            "shortcuts": self.show,
        }

        self.button = QPushButton("Shortcuts")

        self.button.setToolTip(
            "Configure keyboard shortcuts"
        )

        self.button.clicked.connect(self.show)

        window.workflow_toolbar.addWidget(self.button)

        self.install_bindings()

    def install_bindings(self):
        for shortcut in self.bindings.values():
            shortcut.setEnabled(False)
            shortcut.deleteLater()

        self.bindings.clear()

        for action, sequence in self.values.items():
            if not sequence:
                continue

            shortcut = QShortcut(
                QKeySequence.fromString(
                    sequence,
                    QKeySequence.SequenceFormat.PortableText
                ),
                self.window
            )

            shortcut.setContext(
                Qt.ShortcutContext.WindowShortcut
            )

            shortcut.setAutoRepeat(False)

            shortcut.activated.connect(
                lambda a=action: self.dispatch(a)
            )

            shortcut.setEnabled(not self.dialog_open)

            self.bindings[action] = shortcut

    def apply(self, values):
        validated = validate_shortcuts(values)

        self.values = self.settings.save(validated)

        self.install_bindings()

    def dispatch(self, action):
        if self.dialog_open:
            return

        if QApplication.activeModalWidget() is not None:
            return

        callback = self.actions.get(action)

        if callback is not None:
            callback()

    def focus_profile_search(self):
        self.window.search.setFocus()
        self.window.search.selectAll()

    def focus_quick_command(self):
        field = self.window.quick_command.command

        if field.isEnabled():
            field.setFocus()
            field.selectAll()

    def click_toolbar_button(self, text):
        toolbar = self.window.workflow_toolbar

        for index in range(toolbar.count()):
            widget = toolbar.itemAt(index).widget()

            if (
                isinstance(widget, QPushButton)
                and widget.text() == text
                and widget.isEnabled()
            ):
                widget.click()
                return True

        return False

    def copy_output(self):
        self.click_toolbar_button("Copy")

    def save_output(self):
        self.click_toolbar_button("Save output")

    def clear_output(self):
        answer = QMessageBox.question(
            self.window,
            "Clear terminal output",
            "Clear the active terminal's output?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer == QMessageBox.StandardButton.Yes:
            self.click_toolbar_button("Clear")

    def open_workflows(self):
        self.click_toolbar_button("Workflows")

    def show(self):
        if self.dialog_open:
            return

        self.dialog_open = True

        for shortcut in self.bindings.values():
            shortcut.setEnabled(False)

        try:
            dialog = ShortcutDialog(
                self.window,
                self
            )

            dialog.exec()
            dialog.deleteLater()

        finally:
            self.dialog_open = False

            for shortcut in self.bindings.values():
                shortcut.setEnabled(True)
