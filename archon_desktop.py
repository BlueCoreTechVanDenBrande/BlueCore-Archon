from pathlib import Path

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QDialogButtonBox,
)

from PyQt6.QtCore import Qt


# ==================================================
# CONFIGURATION
# ==================================================

APP_DIRECTORY = Path(__file__).resolve().parent
ICON_FILE = APP_DIRECTORY / "assets" / "archon.svg"

APPLICATION_NAME = "BlueCore Archon"
ORGANIZATION_NAME = "BlueCore"
DESKTOP_ID = "bluecore-archon"

SLOGAN = "DEFINE. CONTROL. EXECUTE."

ABOUT_WIDTH = 460
ABOUT_ICON_SIZE = 112
HEADER_LOGO_SIZE = 64


def application_icon():
    icon = QIcon(str(ICON_FILE))

    if icon.isNull():
        raise RuntimeError(
            f"Unable to load Archon icon: {ICON_FILE}"
        )

    return icon


def configure_application():
    app = QApplication.instance()

    if app is None:
        raise RuntimeError(
            "QApplication has not been initialized."
        )

    app.setApplicationName(APPLICATION_NAME)
    app.setApplicationDisplayName(APPLICATION_NAME)
    app.setDesktopFileName(DESKTOP_ID)
    app.setWindowIcon(application_icon())

    # Existing QSettings organization and application
    # identifiers are intentionally left unchanged.



# ==================================================
# BRAND SIGNATURE CONFIGURATION
# ==================================================

BRAND_SIGNATURE = "BlueCore Tech"
BRAND_TAGLINE = "ENGINEERED FOR CONTROL"
BRAND_COLOR = "#299cf0"
BRAND_SECONDARY_COLOR = "#8196ad"
BRAND_SIGNATURE_SIZE = 16
BRAND_VERSION_SIZE = 11
BRAND_TAGLINE_SIZE = 9


def install_brand_signature(window):
    import re
    from html import escape
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QLabel

    version_label = None
    version = None

    for label in window.findChildren(QLabel):
        content = label.text().strip()

        match = re.fullmatch(
            r"v?(\d+\.\d+\.\d+(?:-[\w.]+)?)"
            r"\s*\|\s*M\d+(?:-[A-Z0-9]+)?",
            content
        )

        if match:
            version_label = label
            version = match.group(1)
            break

    if version_label is None:
        raise RuntimeError(
            "Archon version header not found."
        )

    version_label.setObjectName(
        "archonBrandSignature"
    )

    version_label.setTextFormat(
        Qt.TextFormat.RichText
    )

    version_label.setAlignment(
        Qt.AlignmentFlag.AlignRight
        | Qt.AlignmentFlag.AlignVCenter
    )

    version_label.setText(
        f'<div align="right">'
        f'<span style="'
        f'color:{BRAND_SECONDARY_COLOR};'
        f'font-size:{BRAND_VERSION_SIZE}px;">'
        f'v{escape(version)}</span>'
        f'<br>'
        f'<span style="'
        f'color:{BRAND_COLOR};'
        f'font-size:{BRAND_SIGNATURE_SIZE}px;'
        f'font-weight:600;'
        f'font-style:italic;">'
        f'{escape(BRAND_SIGNATURE)}</span>'
        f'<br>'
        f'<span style="'
        f'color:{BRAND_SECONDARY_COLOR};'
        f'font-size:{BRAND_TAGLINE_SIZE}px;">'
        f'{escape(BRAND_TAGLINE)}</span>'
        f'</div>'
    )

    version_label.setToolTip(
        "BlueCore Archon | BlueCore Tech"
    )

    window.brand_signature = version_label


class AboutDialog(QDialog):

    def __init__(self, parent, version, milestone):
        super().__init__(parent)

        self.setWindowTitle(
            "About BlueCore Archon"
        )

        self.setWindowIcon(
            application_icon()
        )

        self.setMinimumWidth(ABOUT_WIDTH)

        root = QVBoxLayout(self)
        root.setSpacing(14)

        logo = QLabel()

        logo.setPixmap(
            application_icon().pixmap(
                ABOUT_ICON_SIZE,
                ABOUT_ICON_SIZE
            )
        )

        logo.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        root.addWidget(logo)

        heading = QLabel(
            "BLUECORE ARCHON"
        )

        heading.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        heading.setStyleSheet(
            "font-size: 24px;"
            "font-weight: 700;"
            "color: #299cf0;"
        )

        root.addWidget(heading)

        slogan = QLabel(SLOGAN)

        slogan.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        root.addWidget(slogan)

        release = QLabel(
            f"Version: {version}"
        )

        release.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        root.addWidget(release)

        description = QLabel(
            "Linux Command Management\n\n"
            "Create profiles, organize commands, "
            "configure variables, manage processes "
            "and control your Linux workflow.\n\n"
            "Developed by BlueCore Tech."
        )

        description.setWordWrap(True)

        description.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        root.addWidget(description)

        controls = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Close
        )

        controls.rejected.connect(
            self.reject
        )

        root.addWidget(controls)


class DesktopController:

    def __init__(self, window, version, milestone):
        self.window = window
        self.version = version
        self.milestone = milestone
        self.button = None

    def install(self):
        configure_application()

        self.window.setWindowIcon(
            application_icon()
        )

        install_brand_signature(self.window)

        self.button = QPushButton("About")

        self.button.setIcon(
            application_icon()
        )

        self.button.setToolTip(
            "About BlueCore Archon"
        )

        self.button.clicked.connect(
            self.show_about
        )

        toolbar = (
            self.window.command_button_view.toolbar
        )

        toolbar.insertWidget(
            max(0, toolbar.count() - 1),
            self.button
        )

    def show_about(self):
        dialog = AboutDialog(
            self.window,
            self.version,
            self.milestone
        )

        dialog.exec()
