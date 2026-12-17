import os
import sys
import sqlite3
import tempfile
import unittest

from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtWidgets import QApplication

from archon_database import ArchonDatabase
from archon_commands import CommandDialog
from archon_variables import VariableDialog

from archon_variable_config import (
    normalize_configuration,
    encode_configuration,
    decode_configuration,
    configuration_from_record,
    VariableConfigurationDialog,
)


INTEGER = {
    "value": {
        "type": "Integer",
        "options": [],
    }
}

DROPDOWN = {
    "value": {
        "type": "Dropdown",
        "options": ["Red", "Blue"],
    }
}


class ConfigurationTests(unittest.TestCase):

    def test_empty_configuration(self):
        self.assertEqual(
            normalize_configuration(
                "printf {value}", {}
            ),
            {}
        )

    def test_integer_configuration(self):
        self.assertEqual(
            normalize_configuration(
                "printf {value}", INTEGER
            ),
            INTEGER
        )

    def test_dropdown_configuration(self):
        self.assertEqual(
            normalize_configuration(
                "printf {value}", DROPDOWN
            ),
            DROPDOWN
        )

    def test_text_default_omitted(self):
        self.assertEqual(
            normalize_configuration(
                "printf {value}",
                {"value": {"type": "Text"}}
            ),
            {}
        )

    def test_removed_variable(self):
        self.assertEqual(
            normalize_configuration(
                "printf {other}", INTEGER
            ),
            {}
        )

    def test_invalid_type(self):
        with self.assertRaises(ValueError):
            normalize_configuration(
                "printf {value}",
                {"value": {"type": "Unknown"}}
            )

    def test_empty_dropdown(self):
        with self.assertRaises(ValueError):
            normalize_configuration(
                "printf {value}",
                {
                    "value": {
                        "type": "Dropdown",
                        "options": [],
                    }
                }
            )

    def test_invalid_dropdown_options(self):
        with self.assertRaises(ValueError):
            normalize_configuration(
                "printf {value}",
                {
                    "value": {
                        "type": "Dropdown",
                        "options": [123],
                    }
                }
            )

    def test_roundtrip(self):
        encoded = encode_configuration(
            "printf {value}", DROPDOWN
        )

        self.assertEqual(
            decode_configuration(
                "printf {value}", encoded
            ),
            DROPDOWN
        )

    def test_invalid_json(self):
        with self.assertRaises(ValueError):
            decode_configuration(
                "printf {value}", "{invalid"
            )

    def test_old_record_compatible(self):
        self.assertEqual(
            configuration_from_record({
                "command": "printf {value}"
            }),
            {}
        )


class DatabaseTests(unittest.TestCase):

    def setUp(self):
        self.db = ArchonDatabase(":memory:")
        self.profile = self.db.create_profile("Test")

    def tearDown(self):
        self.db.close()

    def create(self, configuration=None):
        return self.db.create_command(
            self.profile,
            "Example",
            "printf {value}",
            variable_config=configuration
        )

    def test_default_configuration(self):
        cid = self.create()

        self.assertEqual(
            configuration_from_record(
                self.db.get_command(cid)
            ),
            {}
        )

    def test_save_configuration(self):
        cid = self.create(INTEGER)

        self.assertEqual(
            configuration_from_record(
                self.db.get_command(cid)
            ),
            INTEGER
        )

    def test_update_configuration(self):
        cid = self.create(INTEGER)

        self.db.update_command(
            cid,
            "Example",
            "printf {value}",
            variable_config=DROPDOWN
        )

        self.assertEqual(
            configuration_from_record(
                self.db.get_command(cid)
            ),
            DROPDOWN
        )

    def test_update_preserves_configuration(self):
        cid = self.create(INTEGER)

        self.db.update_command(
            cid,
            "Renamed",
            "printf {value}"
        )

        self.assertEqual(
            configuration_from_record(
                self.db.get_command(cid)
            ),
            INTEGER
        )

    def test_clear_configuration(self):
        cid = self.create(INTEGER)

        self.db.update_command(
            cid,
            "Example",
            "printf {value}",
            variable_config={}
        )

        self.assertEqual(
            configuration_from_record(
                self.db.get_command(cid)
            ),
            {}
        )

    def test_removed_variable_pruned(self):
        cid = self.create(INTEGER)

        self.db.update_command(
            cid,
            "Example",
            "printf {other}"
        )

        self.assertEqual(
            configuration_from_record(
                self.db.get_command(cid)
            ),
            {}
        )

    def test_duplicate_profile(self):
        self.create(DROPDOWN)

        duplicate = self.db.duplicate_profile(
            self.profile, "Copy"
        )

        record = self.db.commands(duplicate)[0]

        self.assertEqual(
            configuration_from_record(record),
            DROPDOWN
        )

    def test_invalid_configuration_not_saved(self):
        with self.assertRaises(ValueError):
            self.create({
                "value": {"type": "Unknown"}
            })

        self.assertEqual(
            len(self.db.commands(self.profile)), 0
        )

    def test_delete_command(self):
        cid = self.create(INTEGER)
        self.db.delete_command(cid)

        self.assertIsNone(
            self.db.get_command(cid)
        )


class PersistenceTests(unittest.TestCase):

    def test_restart_persistence(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "archon.db"

            db = ArchonDatabase(path)

            profile = db.create_profile("Test")

            cid = db.create_command(
                profile,
                "Example",
                "printf {value}",
                variable_config=DROPDOWN
            )

            db.close()

            db = ArchonDatabase(path)

            try:
                self.assertEqual(
                    configuration_from_record(
                        db.get_command(cid)
                    ),
                    DROPDOWN
                )
            finally:
                db.close()

    def test_legacy_database_migration(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "legacy.db"

            connection = sqlite3.connect(path)

            connection.executescript("""
                CREATE TABLE profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE commands (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    command TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    working_directory TEXT DEFAULT '',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(profile_id)
                        REFERENCES profiles(id)
                        ON DELETE CASCADE
                );

                INSERT INTO profiles(name)
                VALUES ('Existing');

                INSERT INTO commands(
                    profile_id, name, command
                )
                VALUES (
                    1, 'Existing command', 'printf {value}'
                );
            """)

            connection.close()

            db = ArchonDatabase(path)

            try:
                record = db.get_command(1)

                self.assertEqual(
                    record["name"], "Existing command"
                )

                self.assertEqual(
                    record["command"], "printf {value}"
                )

                self.assertEqual(
                    configuration_from_record(record),
                    {}
                )

            finally:
                db.close()


class InterfaceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_saved_integer_input(self):
        dialog = VariableDialog(
            None,
            "printf {value}",
            INTEGER
        )

        self.assertEqual(
            dialog.typed_fields["value"].current_type(),
            "Integer"
        )

        dialog.close()

    def test_saved_dropdown_input(self):
        dialog = VariableDialog(
            None,
            "printf {value}",
            DROPDOWN
        )

        field = dialog.typed_fields["value"]

        self.assertEqual(
            field.current_type(),
            "Dropdown"
        )

        self.assertEqual(
            field.options,
            ["Red", "Blue"]
        )

        field.dropdown.setCurrentText("Blue")

        self.assertEqual(
            dialog.current_values(),
            {"value": "Blue"}
        )

        dialog.close()

    def test_default_text_unchanged(self):
        dialog = VariableDialog(
            None, "printf {value}"
        )

        self.assertEqual(
            dialog.typed_fields["value"].current_type(),
            "Text"
        )

        dialog.close()

    def test_config_editor_loads_saved_type(self):
        dialog = VariableConfigurationDialog(
            None,
            "printf {value}",
            INTEGER
        )

        kind, options = dialog.rows["value"]

        self.assertEqual(
            kind.currentText(),
            "Integer"
        )

        dialog.close()

    def test_config_editor_loads_dropdown(self):
        dialog = VariableConfigurationDialog(
            None,
            "printf {value}",
            DROPDOWN
        )

        self.assertEqual(
            dialog.current_configuration(),
            DROPDOWN
        )

        dialog.close()

    def test_config_editor_changes_type(self):
        dialog = VariableConfigurationDialog(
            None, "printf {value}"
        )

        kind, options = dialog.rows["value"]

        kind.setCurrentText("Integer")

        self.assertEqual(
            dialog.current_configuration(),
            INTEGER
        )

        dialog.close()

    def test_command_editor_without_variables(self):
        dialog = CommandDialog()

        dialog.command.setText("df -h")

        self.assertFalse(
            dialog.configure_variables_button.isEnabled()
        )

        dialog.close()

    def test_command_editor_with_variables(self):
        dialog = CommandDialog()

        dialog.command.setText("printf {value}")

        self.assertTrue(
            dialog.configure_variables_button.isEnabled()
        )

        dialog.close()

    def test_command_editor_existing_configuration(self):
        dialog = CommandDialog(
            record={
                "name": "Example",
                "command": "printf {value}",
                "description": "",
                "working_directory": "",
                "variable_config": encode_configuration(
                    "printf {value}", INTEGER
                ),
            }
        )

        self.assertEqual(
            dialog.variable_configuration,
            INTEGER
        )

        self.assertIn(
            "1 configured",
            dialog.variable_summary.text()
        )

        dialog.close()

    def test_result_tuple_unchanged(self):
        dialog = CommandDialog()

        dialog.name.setText("Example")
        dialog.command.setText("printf {value}")

        dialog.variable_configuration = INTEGER
        dialog.validate()

        self.assertEqual(
            dialog.result_values(),
            (
                "Example",
                "printf {value}",
                "",
                "",
            )
        )

        dialog.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
