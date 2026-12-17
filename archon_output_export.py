import html
import os
import tempfile

from datetime import datetime
from pathlib import Path

from PyQt6.QtWidgets import (
    QPushButton,
    QFileDialog,
    QMessageBox,
)


# ==================================================
# CONFIGURATION
# ==================================================

APP_NAME = "BlueCore Archon"
DEVELOPER = "BlueCore Tech"

DEFAULT_DIRECTORY = Path.home() / "Documents"

FILENAME_PREFIX = "BlueCore_Archon_Output"

TEXT_FILTER = "Text files (*.txt)"
HTML_FILTER = "HTML reports (*.html)"

BACKGROUND_COLOR = "#0b111b"
PANEL_COLOR = "#0d1622"
ACCENT_COLOR = "#299cf0"
OUTPUT_COLOR = "#52d99b"
TEXT_COLOR = "#dbe7f5"


# ==================================================
# EXPORT UTILITIES
# ==================================================

def default_filename(extension="txt", timestamp=None):
    timestamp = timestamp or datetime.now()

    return (
        f"{FILENAME_PREFIX}_"
        f"{timestamp.strftime('%Y-%m-%d_%H%M%S')}"
        f".{extension}"
    )


def normalize_destination(filename, selected_filter):
    path = Path(filename).expanduser()

    if path.suffix.lower() in (".txt", ".html"):
        return path

    extension = (
        ".html"
        if selected_filter == HTML_FILTER
        else ".txt"
    )

    return path.with_suffix(extension)


def render_html(output, timestamp=None):
    timestamp = timestamp or datetime.now()

    escaped_output = html.escape(output)

    date = html.escape(
        timestamp.strftime("%Y-%m-%d %H:%M:%S")
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport"
      content="width=device-width, initial-scale=1">
<title>{APP_NAME} - Terminal output</title>
<style>
body {{
    background: {BACKGROUND_COLOR};
    color: {TEXT_COLOR};
    font-family: Arial, sans-serif;
    margin: 32px;
}}
header {{
    border-bottom: 2px solid {ACCENT_COLOR};
    padding-bottom: 18px;
}}
h1 {{
    color: {ACCENT_COLOR};
    margin-bottom: 8px;
}}
pre {{
    background: {PANEL_COLOR};
    color: {OUTPUT_COLOR};
    padding: 20px;
    border: 1px solid #25374c;
    border-radius: 8px;
    font-family: monospace;
    font-size: 14px;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    tab-size: 4;
}}
footer {{
    margin-top: 24px;
    color: #8196ad;
}}
@media print {{
    body {{
        background: white;
        color: black;
    }}
    pre {{
        background: white;
        color: black;
    }}
}}
</style>
</head>
<body>
<header>
<h1>BLUECORE ARCHON</h1>
<p>DEFINE. CONTROL. EXECUTE.</p>
<p>Terminal output report</p>
<p>Exported: {date}</p>
</header>
<main>
<pre>{escaped_output}</pre>
</main>
<footer>
Developed by {DEVELOPER}
</footer>
</body>
</html>
"""


def atomic_write(path, content):
    path = Path(path)
    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=path.parent,
            prefix=".archon-output-",
            suffix=".tmp",
            delete=False
        ) as handle:

            temporary = Path(handle.name)

            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())

        os.replace(temporary, path)

    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def export_output(path, output, timestamp=None):
    path = Path(path)

    if not isinstance(output, str):
        raise ValueError("Invalid terminal output.")

    if not output.strip():
        raise ValueError("Terminal output is empty.")

    extension = path.suffix.lower()

    if extension == ".txt":
        content = output

    elif extension == ".html":
        content = render_html(output, timestamp)

    else:
        raise ValueError(
            "Unsupported output file format."
        )

    atomic_write(path, content)

    return path


# ==================================================
# OUTPUT EXPORT CONTROLLER
# ==================================================

class OutputExportController:

    def __init__(self, window, toolbar):
        self.window = window
        self.output = window.output

        self.last_directory = (
            DEFAULT_DIRECTORY
            if DEFAULT_DIRECTORY.is_dir()
            else Path.home()
        )

        self.button = QPushButton("Save output")

        self.button.setToolTip(
            "Save terminal output as TXT or HTML"
        )

        self.button.clicked.connect(
            self.save_output
        )

        toolbar.addWidget(self.button)

        self.output.textChanged.connect(
            self.update_controls
        )

        self.update_controls()

    def set_output(self, output):
        if output is not self.output:
            self.output.textChanged.disconnect(
                self.update_controls
            )
            self.output = output
            self.output.textChanged.connect(
                self.update_controls
            )
        self.update_controls()

    def update_controls(self):
        self.button.setEnabled(
            bool(self.output.toPlainText().strip())
        )

    def save_output(self):
        if not self.output.toPlainText().strip():
            return

        filename, selected_filter = (
            QFileDialog.getSaveFileName(
                self.window,
                "Save terminal output",
                str(
                    self.last_directory /
                    default_filename()
                ),
                f"{TEXT_FILTER};;{HTML_FILTER}"
            )
        )

        if not filename:
            return

        destination = normalize_destination(
            filename,
            selected_filter
        )

        # The native dialog confirms an existing
        # filename. Check again if the extension
        # was changed after that dialog.

        if (
            destination != Path(filename).expanduser()
            and destination.exists()
        ):
            answer = QMessageBox.question(
                self.window,
                "Replace existing file?",
                f"Replace {destination.name}?",
                QMessageBox.StandardButton.Yes |
                QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )

            if answer != QMessageBox.StandardButton.Yes:
                return

        # Capture the current output at save time.
        # Do not modify or clear the terminal.

        snapshot = self.output.toPlainText()

        try:
            export_output(destination, snapshot)

        except (OSError, ValueError) as error:
            QMessageBox.warning(
                self.window,
                "Output export failed",
                str(error)
            )
            return

        self.last_directory = destination.parent

        QMessageBox.information(
            self.window,
            "Terminal output saved",
            f"Saved successfully:\n{destination}"
        )
