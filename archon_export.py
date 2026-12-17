import json
import os
import re
import sqlite3
import tempfile

from datetime import datetime
from pathlib import Path

from PyQt6.QtWidgets import (
    QPushButton,
    QMenu,
    QFileDialog,
    QMessageBox,
)

from archon_appearance import load_appearance
from archon_variables import extract_variables


# ==================================================
# CONFIGURATION
# ==================================================

EXPORT_FORMAT = "bluecore-archon"
EXPORT_SCHEMA_VERSION = 1
EXPORT_APP_VERSION = "1.1.0"

EXPORT_ALL_FILENAME = "BlueCore_Archon_Profiles.json"
EXPORT_FILE_FILTER = "Archon JSON files (*.json)"
EXPORT_ENCODING = "utf-8"
EXPORT_INDENT = 2

EXPORT_BUTTON_TEXT = "Export"
EXPORT_PROFILE_TEXT = "Export selected profile..."
EXPORT_ALL_TEXT = "Export all profiles..."


def safe_filename(name):
    name = re.sub(
        r"[^A-Za-z0-9._-]+",
        "_",
        str(name)
    )

    name = name.strip("._-")

    return name[:100] or "Profile"


def profile_filename(name):
    return (
        "BlueCore_Archon_"
        + safe_filename(name)
        + ".json"
    )


def normalize_export_path(path):
    path = Path(path).expanduser()

    if path.suffix.lower() != ".json":
        path = Path(str(path) + ".json")

    return path


class ProfileExporter:

    def __init__(
        self,
        database,
        favorites,
        appearance_loader=load_appearance
    ):
        self.database = database
        self.favorites = favorites
        self.appearance_loader = appearance_loader

    def command_record(self, command):
        command_id = command["id"]

        appearance = self.appearance_loader(
            command_id
        )

        variables = extract_variables(
            command["command"]
        )

        return {
                   **export_variable_config(command),
            "name": command["name"],
            "command": command["command"],
            "description": command["description"] or "",
            "working_directory":
                command["working_directory"] or "",
            "variables": list(variables),
            "favorite": self.favorites.contains(
                command_id
            ),
            "appearance": {
                "color": appearance["color"],
                "icon": appearance["icon"],
            },
        }

    def profile_record(self, profile):
        commands = self.database.commands(
            profile["id"]
        )

        return {
                   **export_category(self.database.connection, int(profile['id'])),
            "name": profile["name"],
            "commands": [
                self.command_record(command)
                for command in commands
            ],
        }

    def build(self, profile_id=None):
        profiles = self.database.profiles()

        if profile_id is not None:
            profiles = [
                profile for profile in profiles
                if profile["id"] == profile_id
            ]

            if not profiles:
                raise ValueError(
                    "Selected profile no longer exists."
                )

        records = [
            self.profile_record(profile)
            for profile in profiles
        ]

        return {
            "format": EXPORT_FORMAT,
            "schema_version": EXPORT_SCHEMA_VERSION,
            "application_version": EXPORT_APP_VERSION,
            "exported_at":
                datetime.now().astimezone().isoformat(),
            "scope": (
                "all_profiles"
                if profile_id is None
                else "single_profile"
            ),
            "profile_count": len(records),
            "command_count": sum(
                len(profile["commands"])
                for profile in records
            ),
            "profiles": records,
        }

    def write(self, path, profile_id=None):
        path = normalize_export_path(path)

        payload = self.build(profile_id)

        temporary_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding=EXPORT_ENCODING,
                dir=path.parent,
                prefix=".archon_export_",
                suffix=".tmp",
                delete=False,
            ) as output:

                temporary_path = Path(output.name)

                json.dump(
                    payload,
                    output,
                    ensure_ascii=False,
                    indent=EXPORT_INDENT,
                    allow_nan=False,
                )

                output.write("\n")
                output.flush()
                os.fsync(output.fileno())

            os.replace(
                temporary_path,
                path
            )

        finally:
            if (
                temporary_path is not None
                and temporary_path.exists()
            ):
                temporary_path.unlink()

        return path, payload


class ExportController:

    def __init__(self, window):
        self.window = window

        self.exporter = ProfileExporter(
            window.db,
            window.favorites.database
        )

        self.button = None
        self.menu = None
        self.profile_action = None
        self.all_action = None

    def install(self):
        self.button = QPushButton(
            EXPORT_BUTTON_TEXT
        )

        self.button.setToolTip(
            "Export profiles and saved commands "
            "to an Archon JSON file."
        )

        self.menu = QMenu(self.button)

        self.profile_action = self.menu.addAction(
            EXPORT_PROFILE_TEXT
        )

        self.all_action = self.menu.addAction(
            EXPORT_ALL_TEXT
        )

        self.profile_action.triggered.connect(
            self.export_selected
        )

        self.all_action.triggered.connect(
            self.export_all
        )

        self.menu.aboutToShow.connect(
            self.update_controls
        )

        self.button.setMenu(self.menu)

        toolbar = (
            self.window.command_button_view.toolbar
        )

        toolbar.insertWidget(
            max(0, toolbar.count() - 1),
            self.button
        )

        self.window.profile_list.currentItemChanged.connect(
            self.update_controls
        )

        self.update_controls()

    def update_controls(self, *_args):
        if getattr(
            self.window,
            "_archon_closing",
            False
        ):
            return

        selected = self.window.selected_profile()

        has_profiles = bool(
            self.window.db.profiles()
        )

        self.profile_action.setEnabled(
            selected is not None
        )

        self.all_action.setEnabled(
            has_profiles
        )

        self.button.setEnabled(
            has_profiles
        )

    def export_selected(self):
        selected = self.window.selected_profile()

        if selected is None:
            return False

        profile_id, name = selected

        return self.choose_destination(
            profile_filename(name),
            profile_id
        )

    def export_all(self):
        return self.choose_destination(
            EXPORT_ALL_FILENAME,
            None
        )

    def choose_destination(
        self,
        filename,
        profile_id
    ):
        path, _selected_filter = (
            QFileDialog.getSaveFileName(
                self.window,
                "Export Archon profiles",
                str(Path.home() / filename),
                EXPORT_FILE_FILTER,
            )
        )

        if not path:
            return False

        normalized = normalize_export_path(path)

        # QFileDialog already confirms overwriting the
        # original filename. Confirm separately if
        # normalization added the JSON extension.

        if (
            normalized != Path(path).expanduser()
            and normalized.exists()
        ):
            answer = QMessageBox.question(
                self.window,
                "Replace export file",
                f"Replace existing file?\n\n{normalized}",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )

            if answer != QMessageBox.StandardButton.Yes:
                return False

        return self.export_to(
            normalized,
            profile_id
        )

    def export_to(self, path, profile_id=None):
        try:
            destination, payload = (
                self.exporter.write(
                    path,
                    profile_id
                )
            )

        except (
            OSError,
            ValueError,
            TypeError,
            sqlite3.Error
        ) as error:

            self.window.show_error(error)
            return False

        profiles = payload["profile_count"]
        commands = payload["command_count"]

        self.window.log(
            f"Exported {profiles} profile(s), "
            f"{commands} command(s): {destination}"
        )

        QMessageBox.information(
            self.window,
            "Export complete",
            f"Profiles: {profiles}\n"
            f"Commands: {commands}\n\n"
            f"Saved to:\n{destination}"
        )

        return True


from archon_portability import (
    export_category,
    export_variable_config,
)
