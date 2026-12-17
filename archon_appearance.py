from PyQt6.QtCore import QSettings, QSize
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QComboBox,
    QPushButton,
    QColorDialog,
    QDialogButtonBox,
    QStyle,
    QApplication,
)

# ==================================================
# CONFIGURATION
# ==================================================

SETTINGS_ORGANIZATION = "BlueCore"
SETTINGS_APPLICATION = "Archon"
DEFAULT_COLOR = "#142c40"
DEFAULT_ICON = "None"
DEFAULT_VIEW = 0
ICON_SIZE = 24
DIALOG_WIDTH = 420

COLOR_PRESETS = {
    "BlueCore": "#142c40",
    "Blue": "#174a80",
    "Green": "#195b3b",
    "Red": "#742c36",
    "Orange": "#78461c",
    "Purple": "#503477",
    "Cyan": "#195c68",
    "Gray": "#394553",
}

ICONS = {
    "None": None,
    "Terminal": "SP_ComputerIcon",
    "Folder": "SP_DirIcon",
    "File": "SP_FileIcon",
    "Disk": "SP_DriveHDIcon",
    "Network": "SP_DriveNetIcon",
    "Run": "SP_MediaPlay",
    "Stop": "SP_MediaStop",
    "Information": "SP_MessageBoxInformation",
    "Warning": "SP_MessageBoxWarning",
    "Security": "SP_DialogApplyButton",
    "Settings": "SP_FileDialogDetailedView",
    "Refresh": "SP_BrowserReload",
    "Home": "SP_DirHomeIcon",
}


def settings():
    return QSettings(
        SETTINGS_ORGANIZATION,
        SETTINGS_APPLICATION
    )


def valid_color(value):
    color = QColor(str(value))

    if not color.isValid():
        return DEFAULT_COLOR

    return color.name()


def valid_icon(value):
    return value if value in ICONS else DEFAULT_ICON


def load_appearance(command_id):
    store = settings()
    prefix = f"commands/{int(command_id)}"

    return {
        "color": valid_color(
            store.value(
                prefix + "/color",
                DEFAULT_COLOR
            )
        ),
        "icon": valid_icon(
            store.value(
                prefix + "/icon",
                DEFAULT_ICON
            )
        ),
    }


def save_appearance(command_id, color, icon):
    store = settings()
    prefix = f"commands/{int(command_id)}"

    store.setValue(
        prefix + "/color",
        valid_color(color)
    )

    store.setValue(
        prefix + "/icon",
        valid_icon(icon)
    )

    store.sync()


def reset_appearance(command_id):
    store = settings()

    store.remove(
        f"commands/{int(command_id)}"
    )

    store.sync()


def load_view():
    value = settings().value(
        "interface/view",
        DEFAULT_VIEW
    )

    try:
        value = int(value)
    except (ValueError, TypeError):
        return DEFAULT_VIEW

    return value if value in (0, 1) else DEFAULT_VIEW


def save_view(index):
    if index not in (0, 1):
        raise ValueError("Invalid view index.")

    store = settings()

    store.setValue(
        "interface/view",
        index
    )

    store.sync()


def make_icon(name):
    from PyQt6.QtGui import QIcon

    name = valid_icon(name)
    standard = ICONS[name]

    if standard is None:
        return QIcon()

    return QApplication.style().standardIcon(
        getattr(QStyle.StandardPixmap, standard)
    )


def appearance_style(color):
    base = QColor(valid_color(color))
    hover = base.lighter(135)
    pressed = base.darker(125)
    border = base.lighter(165)

    def foreground(background):
        channels = [
            background.redF(),
            background.greenF(),
            background.blueF(),
        ]

        linear = [
            c / 12.92 if c <= 0.04045
            else ((c + 0.055) / 1.055) ** 2.4
            for c in channels
        ]

        luminance = (
            0.2126 * linear[0]
            + 0.7152 * linear[1]
            + 0.0722 * linear[2]
        )

        return (
            "#ffffff"
            if luminance < 0.179
            else "#101010"
        )

    return f"""
QPushButton {{
    background-color: {base.name()};
    color: {foreground(base)};
    border: 1px solid {border.name()};
    border-radius: 6px;
    padding: 12px;
    font-size: 13px;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: {hover.name()};
    color: {foreground(hover)};
    border-color: {border.name()};
}}
QPushButton:pressed {{
    background-color: {pressed.name()};
    color: {foreground(pressed)};
}}
QPushButton:disabled {{
    background-color: #182331;
    color: #718096;
    border-color: #263544;
}}
"""


def apply_appearance(button, command_id):
    appearance = load_appearance(command_id)

    if appearance["color"] != DEFAULT_COLOR:
        button.setStyleSheet(
            appearance_style(
                appearance["color"]
            )
        )

    button.setIcon(
        make_icon(appearance["icon"])
    )

    button.setIconSize(
        QSize(ICON_SIZE, ICON_SIZE)
    )


class AppearanceDialog(QDialog):

    def __init__(self, parent, command_id, name):
        super().__init__(parent)

        self.command_id = command_id

        appearance = load_appearance(
            command_id
        )

        self.color = appearance["color"]

        self.setWindowTitle(
            "Customize command button"
        )

        self.resize(DIALOG_WIDTH, 280)

        root = QVBoxLayout(self)
        form = QFormLayout()

        self.presets = QComboBox()
        self.presets.addItem("Custom")

        for label in COLOR_PRESETS:
            self.presets.addItem(label)

        for label, color in COLOR_PRESETS.items():
            if color == self.color:
                self.presets.setCurrentText(label)
                break

        self.presets.currentTextChanged.connect(
            self.preset_changed
        )

        form.addRow(
            "Color preset:",
            self.presets
        )

        self.color_button = QPushButton(
            self.color
        )

        self.color_button.clicked.connect(
            self.choose_color
        )

        form.addRow(
            "Custom color:",
            self.color_button
        )

        self.icons = QComboBox()

        for icon in ICONS:
            self.icons.addItem(
                make_icon(icon),
                icon
            )

        self.icons.setCurrentText(
            appearance["icon"]
        )

        self.icons.currentTextChanged.connect(
            self.update_preview
        )

        form.addRow(
            "Button icon:",
            self.icons
        )

        root.addLayout(form)

        self.preview = QPushButton(name)
        self.preview.setMinimumHeight(76)

        root.addWidget(self.preview)

        controls = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
            | QDialogButtonBox.StandardButton.Reset
        )

        controls.accepted.connect(
            self.save
        )

        controls.rejected.connect(
            self.reject
        )

        controls.button(
            QDialogButtonBox.StandardButton.Reset
        ).clicked.connect(
            self.reset_preview
        )

        root.addWidget(controls)

        self.update_preview()

    def preset_changed(self, name):
        if name in COLOR_PRESETS:
            self.color = COLOR_PRESETS[name]
            self.update_preview()

    def choose_color(self):
        selected = QColorDialog.getColor(
            QColor(self.color),
            self,
            "Choose button color"
        )

        if selected.isValid():
            self.color = selected.name()

            self.presets.setCurrentText(
                "Custom"
            )

            self.update_preview()

    def update_preview(self, *_args):
        if not hasattr(self, "preview"):
            return

        self.color_button.setText(
            self.color
        )

        self.preview.setStyleSheet(
            appearance_style(self.color)
        )

        self.preview.setIcon(
            make_icon(
                self.icons.currentText()
            )
        )

        self.preview.setIconSize(
            QSize(ICON_SIZE, ICON_SIZE)
        )

    def reset_preview(self):
        self.color = DEFAULT_COLOR

        self.presets.setCurrentText(
            "BlueCore"
        )

        self.icons.setCurrentText(
            DEFAULT_ICON
        )

        self.update_preview()

    def save(self):
        save_appearance(
            self.command_id,
            self.color,
            self.icons.currentText()
        )

        self.accept()
