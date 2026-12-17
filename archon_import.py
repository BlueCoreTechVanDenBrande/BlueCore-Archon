import json
import sqlite3
import re

from pathlib import Path

from PyQt6.QtWidgets import (
    QPushButton,
    QFileDialog,
    QMessageBox,
    QDialog,
    QVBoxLayout,
    QLabel,
    QPlainTextEdit,
    QDialogButtonBox,
)

from archon_commands import validate_command
from archon_variables import extract_variables
from archon_appearance import (
    ICONS,
    settings,
    save_appearance,
)
from archon_export import (
    EXPORT_FORMAT,
    EXPORT_SCHEMA_VERSION,
)


# ==================================================
# CONFIGURATION
# ==================================================

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PROFILES = 500
MAX_COMMANDS = 10000
MAX_PROFILE_NAME = 100
MAX_COMMAND_NAME = 100
MAX_COMMAND_LENGTH = 32768
MAX_DESCRIPTION_LENGTH = 32768
MAX_DIRECTORY_LENGTH = 4096

IMPORT_DIALOG_WIDTH = 850
IMPORT_DIALOG_HEIGHT = 560

IMPORT_FILE_FILTER = "Archon JSON files (*.json)"


def unique_object(pairs):
    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError(
                f"Duplicate JSON field: {key}"
            )

        result[key] = value

    return result


def reject_constant(value):
    raise ValueError(
        f"Invalid JSON constant: {value}"
    )


def require_text(
    record,
    field,
    maximum,
    allow_empty=False
):
    value = record.get(field)

    if not isinstance(value, str):
        raise ValueError(
            f"Invalid text field: {field}"
        )

    if len(value) > maximum:
        raise ValueError(
            f"Field too long: {field}"
        )

    if "\x00" in value:
        raise ValueError(
            f"Invalid null character: {field}"
        )

    if not allow_empty and not value.strip():
        raise ValueError(
            f"Empty field: {field}"
        )

    return value


def validate_payload(payload):
    if not isinstance(payload, dict):
        raise ValueError(
            "Expected a JSON object."
        )

    if payload.get("format") != EXPORT_FORMAT:
        raise ValueError(
            "Not a BlueCore Archon export."
        )

    schema = payload.get("schema_version")

    if (
        type(schema) is not int
        or schema != EXPORT_SCHEMA_VERSION
    ):
        raise ValueError(
            "Unsupported export schema."
        )

    scope = payload.get("scope")

    if scope not in (
        "single_profile",
        "all_profiles"
    ):
        raise ValueError(
            "Invalid export scope."
        )

    profiles = payload.get("profiles")

    if not isinstance(profiles, list):
        raise ValueError(
            "Invalid profiles collection."
        )

    if len(profiles) > MAX_PROFILES:
        raise ValueError(
            "Too many profiles."
        )

    if (
        scope == "single_profile"
        and len(profiles) != 1
    ):
        raise ValueError(
            "Invalid single-profile export."
        )

    result = []
    total = 0

    for profile in profiles:
        if not isinstance(profile, dict):
            raise ValueError(
                "Invalid profile record."
            )

        name = require_text(
            profile,
            "name",
            MAX_PROFILE_NAME
        ).strip()

        commands = profile.get("commands")

        if not isinstance(commands, list):
            raise ValueError(
                f"Invalid commands in {name}"
            )

        total += len(commands)

        if total > MAX_COMMANDS:
            raise ValueError(
                "Too many commands."
            )

        validated = []

        for record in commands:
            if not isinstance(record, dict):
                raise ValueError(
                    "Invalid command record."
                )

            command_name = require_text(
                record,
                "name",
                MAX_COMMAND_NAME
            )

            command = require_text(
                record,
                "command",
                MAX_COMMAND_LENGTH
            )

            description = require_text(
                record,
                "description",
                MAX_DESCRIPTION_LENGTH,
                True
            )

            directory = require_text(
                record,
                "working_directory",
                MAX_DIRECTORY_LENGTH,
                True
            )

            favorite = record.get("favorite")

            if type(favorite) is not bool:
                raise ValueError(
                    "Invalid favorite value."
                )

            appearance = record.get("appearance")

            if not isinstance(appearance, dict):
                raise ValueError(
                    "Invalid appearance."
                )

            color = appearance.get("color")
            icon = appearance.get("icon")

            if (
                not isinstance(color, str)
                or not re.fullmatch(
                    r"#[0-9a-fA-F]{6}", color
                )
            ):
                raise ValueError(
                    "Invalid button color."
                )

            if (
                not isinstance(icon, str)
                or icon not in ICONS
            ):
                raise ValueError(
                    "Invalid button icon."
                )

            variables = record.get("variables")

            if (
                not isinstance(variables, list)
                or not all(
                    isinstance(value, str)
                    for value in variables
                )
                or variables != list(
                    extract_variables(command)
                )
            ):
                raise ValueError(
                    "Invalid variable metadata."
                )

            validated.append({
                "name": command_name,
                "command": command,
                "description": description,
                "working_directory": directory,
                "variables": variables,
                "favorite": favorite,
                "appearance": {
                    "color": color.lower(),
                    "icon": icon,
                },
            })
            if "variable_config" in record:
                validated[-1]["variable_config"] = (
                    validate_variable_config(
                        validated[-1]["command"],
                        record["variable_config"]
                    )
                )

        result.append({
            "name": name,
            "commands": validated,
        })
        if "category" in profile:
            result[-1]["category"] = (
                validate_category(profile["category"])
            )

    if (
        type(payload.get("profile_count")) is not int
        or payload["profile_count"] != len(result)
    ):
        raise ValueError(
            "Profile count mismatch."
        )

    if (
        type(payload.get("command_count")) is not int
        or payload["command_count"] != total
    ):
        raise ValueError(
            "Command count mismatch."
        )

    return result


def read_import(path):
    path = Path(path)

    with path.open("rb") as source:
        raw = source.read(MAX_FILE_SIZE + 1)

    if len(raw) > MAX_FILE_SIZE:
        raise ValueError(
            "Import file exceeds size limit."
        )

    payload = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=unique_object,
        parse_constant=reject_constant,
    )

    return validate_payload(payload)


def unique_profile_name(name, occupied):
    candidate = name
    number = 1

    while candidate.casefold() in occupied:
        suffix = (
            " (Imported)"
            if number == 1
            else f" (Imported {number})"
        )

        candidate = (
            name[:MAX_PROFILE_NAME - len(suffix)]
            + suffix
        )

        number += 1

    occupied.add(candidate.casefold())

    return candidate


class ProfileImporter:

    def __init__(self, database, favorites):
        self.database = database
        self.favorites = favorites

    def prepare(self, profiles):
        occupied = {
            profile["name"].casefold()
            for profile in self.database.profiles()
        }

        prepared = []

        for profile in profiles:
            target_name = unique_profile_name(
                profile["name"],
                occupied
            )

            commands = []

            for record in profile["commands"]:
                validate_command(
                    record["name"],
                    record["command"],
                    record["working_directory"]
                )

                commands.append(dict(record))

            prepared.append({
                "original_name": profile["name"],
                "name": target_name,
                "commands": commands,
            })
            if "category" in profile:
                prepared[-1]["category"] = profile["category"]

        return prepared

    def apply(self, prepared):
        connection = self.database.connection

        if connection.in_transaction:
            raise RuntimeError(
                "Database transaction already active."
            )

        store = settings()

        if store.status() != store.Status.NoError:
            raise OSError(
                "Appearance settings unavailable."
            )

        created_profiles = []
        created_commands = []
        appearance_backups = {}

        connection.execute("BEGIN IMMEDIATE")

        try:
            for profile in prepared:
                cursor = connection.execute(
                    """
                    INSERT INTO profiles (name)
                    VALUES (?)
                    """,
                    (profile["name"],)
                )

                profile_id = cursor.lastrowid

                created_profiles.append(
                    profile_id
                )
                if "category" in profile:
                    import_category(
                        connection, profile_id, profile["category"]
                    )

                for record in profile["commands"]:
                    cursor = connection.execute(
                        """
                        INSERT INTO commands (
                            profile_id,
                            name,
                            command,
                            description,
                            working_directory
                        )
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            profile_id,
                            record["name"],
                            record["command"],
                            record["description"],
                            record["working_directory"],
                        )
                    )

                    command_id = cursor.lastrowid

                    created_commands.append(
                        command_id
                    )
                    if "variable_config" in record:
                        connection.execute(
                            "UPDATE commands SET variable_config = ? WHERE id = ?",
                            (
                                encode_configuration(
                                    record["command"],
                                    record["variable_config"]
                                ),
                                command_id,
                            )
                        )

                    if record["favorite"]:
                        connection.execute(
                            """
                            INSERT INTO favorites (
                                command_id
                            )
                            VALUES (?)
                            """,
                            (command_id,)
                        )

                    prefix = (
                        f"commands/{command_id}"
                    )

                    for field in ("color", "icon"):
                        key = prefix + "/" + field

                        appearance_backups[key] = (
                            store.contains(key),
                            store.value(key)
                        )

                    appearance = record["appearance"]

                    save_appearance(
                        command_id,
                        appearance["color"],
                        appearance["icon"]
                    )

            store.sync()

            if store.status() != store.Status.NoError:
                raise OSError(
                    "Could not save appearances."
                )

            connection.commit()

        except BaseException:
            connection.rollback()

            for key, previous in (
                appearance_backups.items()
            ):
                existed, value = previous

                if existed:
                    store.setValue(key, value)
                else:
                    store.remove(key)

            store.sync()
            raise

        return {
            "profile_ids": created_profiles,
            "command_ids": created_commands,
            "profile_count": len(created_profiles),
            "command_count": len(created_commands),
        }


class ImportPreview(QDialog):

    def __init__(self, parent, prepared):
        super().__init__(parent)

        self.setWindowTitle(
            "Review profile import"
        )

        self.resize(
            IMPORT_DIALOG_WIDTH,
            IMPORT_DIALOG_HEIGHT
        )

        root = QVBoxLayout(self)

        count = sum(
            len(profile["commands"])
            for profile in prepared
        )

        notice = QLabel(
            f"Profiles: {len(prepared)} | "
            f"Commands: {count}\n\n"
            "Existing profiles will not be overwritten. "
            "Review imported command definitions before "
            "using them. Importing does not execute commands."
        )

        notice.setWordWrap(True)
        root.addWidget(notice)

        preview = QPlainTextEdit()
        preview.setReadOnly(True)

        lines = []

        for profile in prepared:
            lines.append(
                f"PROFILE: {profile['name']}"
            )

            if (
                profile["name"]
                != profile["original_name"]
            ):
                lines.append(
                    "Original name: "
                    + profile["original_name"]
                )

            for command in profile["commands"]:
                lines.extend([
                    "",
                    "  Name: " + command["name"],
                    "  Command: " + command["command"],
                    "  Directory: "
                    + command["working_directory"],
                    "  Description: "
                    + command["description"],
                    "  Favorite: "
                    + str(command["favorite"]),
                    "  Color: "
                    + command["appearance"]["color"],
                    "  Icon: "
                    + command["appearance"]["icon"],
                ])

            lines.extend(["", "=" * 60, ""])

        preview.setPlainText(
            "\n".join(lines)
        )

        root.addWidget(preview, 1)

        controls = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )

        controls.button(
            QDialogButtonBox.StandardButton.Ok
        ).setText("Import profiles")

        controls.button(
            QDialogButtonBox.StandardButton.Cancel
        ).setDefault(True)

        controls.accepted.connect(self.accept)
        controls.rejected.connect(self.reject)

        root.addWidget(controls)


class ImportController:

    def __init__(self, window):
        self.window = window

        self.importer = ProfileImporter(
            window.db,
            window.favorites.database
        )

        self.button = None

    def install(self):
        self.button = QPushButton("Import")

        self.button.setToolTip(
            "Import profiles from an Archon JSON file."
        )

        self.button.clicked.connect(
            self.choose_file
        )

        toolbar = (
            self.window.command_button_view.toolbar
        )

        toolbar.insertWidget(
            max(0, toolbar.count() - 1),
            self.button
        )

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self.window,
            "Import Archon profiles",
            str(Path.home()),
            IMPORT_FILE_FILTER,
        )

        if not path:
            return False

        return self.import_file(path)

    def import_file(self, path):
        try:
            profiles = read_import(path)

            prepared = self.importer.prepare(
                profiles
            )

            if not prepared:
                QMessageBox.information(
                    self.window,
                    "Import",
                    "The file contains no profiles."
                )

                return False

            dialog = ImportPreview(
                self.window,
                prepared
            )

            if (
                dialog.exec()
                != QDialog.DialogCode.Accepted
            ):
                return False

            result = self.importer.apply(
                prepared
            )

        except (
            OSError,
            ValueError,
            TypeError,
            RuntimeError,
            RecursionError,
            sqlite3.Error
        ) as error:
            self.window.show_error(error)
            return False

        self.window.reveal_profile(
            result["profile_ids"][0]
        )

        self.window.favorites.update_controls()

        profiles = result["profile_count"]
        commands = result["command_count"]

        self.window.log(
            f"Imported {profiles} profile(s), "
            f"{commands} command(s): {path}"
        )

        QMessageBox.information(
            self.window,
            "Import complete",
            f"Profiles imported: {profiles}\n"
            f"Commands imported: {commands}\n\n"
            "Existing profiles were preserved."
        )

        return True


from archon_portability import (
    validate_category,
    validate_variable_config,
    import_category,
    encode_configuration,
)
