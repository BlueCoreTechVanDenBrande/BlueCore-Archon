import copy
import json
import os
import sys
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtWidgets import QApplication, QDialog

from archon_database import ArchonDatabase
from archon_favorites import FavoritesDatabase

from archon_appearance import (
    load_appearance,
    save_appearance,
    settings,
)

from archon_export import ProfileExporter

from archon_import import (
    ProfileImporter,
    ImportPreview,
    validate_payload,
    read_import,
    unique_profile_name,
    MAX_FILE_SIZE,
)

from BlueCore_Archon import ArchonWindow


class ImportTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = (
            QApplication.instance()
            or QApplication([])
        )

    def setUp(self):
        self.db = ArchonDatabase(":memory:")

        self.favorites = FavoritesDatabase(
            self.db
        )

        self.profile = self.db.create_profile(
            "System"
        )

        self.command = self.db.create_command(
            self.profile,
            "Disk usage",
            "df -h",
            "Display disk space",
            "/tmp"
        )

        self.favorites.add(self.command)

        self.exporter = ProfileExporter(
            self.db,
            self.favorites,
            lambda cid: {
                "color": "#00ff00",
                "icon": "Disk",
            }
        )

        self.payload = self.exporter.build()

        self.importer = ProfileImporter(
            self.db,
            self.favorites
        )

        self.temp = tempfile.TemporaryDirectory()

        self.path = (
            Path(self.temp.name) / "import.json"
        )

        self.original_settings = {
            key: settings().value(key)
            for key in settings().allKeys()
        }

    def tearDown(self):
        store = settings()

        for key in store.allKeys():
            if key not in self.original_settings:
                store.remove(key)

        for key, value in (
            self.original_settings.items()
        ):
            store.setValue(key, value)

        store.sync()

        self.db.close()
        self.temp.cleanup()

    def prepare(self):
        return self.importer.prepare(
            validate_payload(self.payload)
        )

    def apply(self):
        return self.importer.apply(
            self.prepare()
        )

    def imported_command(self):
        result = self.apply()

        return self.db.get_command(
            result["command_ids"][0]
        )

    def test_01_valid_export(self):
        self.assertEqual(
            len(validate_payload(self.payload)),
            1
        )

    def test_02_invalid_format(self):
        self.payload["format"] = "other"

        with self.assertRaises(ValueError):
            validate_payload(self.payload)

    def test_03_invalid_schema(self):
        self.payload["schema_version"] = 999

        with self.assertRaises(ValueError):
            validate_payload(self.payload)

    def test_04_invalid_scope(self):
        self.payload["scope"] = "other"

        with self.assertRaises(ValueError):
            validate_payload(self.payload)

    def test_05_profile_count_mismatch(self):
        self.payload["profile_count"] = 999

        with self.assertRaises(ValueError):
            validate_payload(self.payload)

    def test_06_command_count_mismatch(self):
        self.payload["command_count"] = 999

        with self.assertRaises(ValueError):
            validate_payload(self.payload)

    def test_07_invalid_color(self):
        record = self.payload["profiles"][0]["commands"][0]

        record["appearance"]["color"] = "invalid"

        with self.assertRaises(ValueError):
            validate_payload(self.payload)

    def test_08_invalid_icon(self):
        record = self.payload["profiles"][0]["commands"][0]

        record["appearance"]["icon"] = "invalid"

        with self.assertRaises(ValueError):
            validate_payload(self.payload)

    def test_09_invalid_favorite(self):
        record = self.payload["profiles"][0]["commands"][0]

        record["favorite"] = "yes"

        with self.assertRaises(ValueError):
            validate_payload(self.payload)

    def test_10_invalid_variables(self):
        record = self.payload["profiles"][0]["commands"][0]

        record["variables"] = ["unexpected"]

        with self.assertRaises(ValueError):
            validate_payload(self.payload)

    def test_11_empty_command(self):
        record = self.payload["profiles"][0]["commands"][0]

        record["command"] = ""

        with self.assertRaises(ValueError):
            validate_payload(self.payload)

    def test_12_empty_profile_name(self):
        self.payload["profiles"][0]["name"] = ""

        with self.assertRaises(ValueError):
            validate_payload(self.payload)

    def test_13_duplicate_profile_name(self):
        self.assertEqual(
            self.prepare()[0]["name"],
            "System (Imported)"
        )

    def test_14_case_insensitive_collision(self):
        self.assertEqual(
            unique_profile_name(
                "SYSTEM",
                {"system"}
            ),
            "SYSTEM (Imported)"
        )

    def test_15_multiple_collisions(self):
        self.assertEqual(
            unique_profile_name(
                "System",
                {
                    "system",
                    "system (imported)"
                }
            ),
            "System (Imported 2)"
        )

    def test_16_new_profile(self):
        result = self.apply()

        self.assertEqual(
            result["profile_count"],
            1
        )

        self.assertEqual(
            len(self.db.profiles()),
            2
        )

    def test_17_existing_profile_preserved(self):
        before = [
            dict(row)
            for row in self.db.commands(self.profile)
        ]

        self.apply()

        self.assertEqual(
            before,
            [
                dict(row)
                for row in self.db.commands(self.profile)
            ]
        )

    def test_18_command_preserved(self):
        self.assertEqual(
            self.imported_command()["command"],
            "df -h"
        )

    def test_19_description_preserved(self):
        self.assertEqual(
            self.imported_command()["description"],
            "Display disk space"
        )

    def test_20_directory_preserved(self):
        self.assertEqual(
            self.imported_command()["working_directory"],
            "/tmp"
        )

    def test_21_favorite_restored(self):
        command = self.imported_command()

        self.assertTrue(
            self.favorites.contains(command["id"])
        )

    def test_22_color_restored(self):
        command = self.imported_command()

        self.assertEqual(
            load_appearance(command["id"])["color"],
            "#00ff00"
        )

    def test_23_icon_restored(self):
        command = self.imported_command()

        self.assertEqual(
            load_appearance(command["id"])["icon"],
            "Disk"
        )

    def test_24_new_database_id(self):
        self.assertNotEqual(
            self.imported_command()["id"],
            self.command
        )

    def test_25_read_export_file(self):
        self.exporter.write(self.path)

        self.assertEqual(
            len(read_import(self.path)),
            1
        )

    def test_26_invalid_json(self):
        self.path.write_text("{invalid")

        with self.assertRaises(ValueError):
            read_import(self.path)

    def test_27_duplicate_json_fields(self):
        self.path.write_text(
            '{"format":"a","format":"b"}'
        )

        with self.assertRaises(ValueError):
            read_import(self.path)

    def test_28_oversized_file(self):
        with self.path.open("wb") as output:
            output.truncate(MAX_FILE_SIZE + 1)

        with self.assertRaises(ValueError):
            read_import(self.path)

    def test_29_empty_profile(self):
        self.db.create_profile("Empty")

        payload = self.exporter.build()

        result = self.importer.apply(
            self.importer.prepare(
                validate_payload(payload)
            )
        )

        self.assertEqual(
            result["profile_count"],
            2
        )

    def test_30_variable_round_trip(self):
        record = self.payload["profiles"][0]["commands"][0]

        record["command"] = 'ls "{directory}"'
        record["variables"] = ["directory"]

        command = self.imported_command()

        self.assertEqual(
            command["command"],
            'ls "{directory}"'
        )

    def test_31_preview_does_not_import(self):
        prepared = self.prepare()

        self.assertEqual(
            len(self.db.profiles()),
            1
        )

        self.assertEqual(len(prepared), 1)

    def test_32_rollback_on_failure(self):
        prepared = self.prepare()

        with patch(
            "archon_import.save_appearance",
            side_effect=OSError("Test failure")
        ):
            with self.assertRaises(OSError):
                self.importer.apply(prepared)

        self.assertEqual(
            len(self.db.profiles()),
            1
        )

        self.assertEqual(
            self.favorites.count(),
            1
        )

    def test_33_existing_appearance_preserved(self):
        save_appearance(
            self.command,
            "#123456",
            "Folder"
        )

        before = load_appearance(
            self.command
        )

        self.apply()

        self.assertEqual(
            load_appearance(self.command),
            before
        )

    def test_34_export_import_round_trip(self):
        command = self.imported_command()

        exporter = ProfileExporter(
            self.db,
            self.favorites
        )

        original = (
            self.payload["profiles"][0]["commands"][0]
        )

        restored = exporter.command_record(
            command
        )

        self.assertEqual(
            original,
            restored
        )

    def test_35_invalid_directory(self):
        record = self.payload["profiles"][0]["commands"][0]

        record["working_directory"] = (
            "/nonexistent_archon_test_directory"
        )

        with self.assertRaises(ValueError):
            self.prepare()

    def test_36_preview_dialog(self):
        dialog = ImportPreview(
            None,
            self.prepare()
        )

        self.assertEqual(
            dialog.windowTitle(),
            "Review profile import"
        )

        dialog.close()

    def test_37_repeat_import(self):
        self.apply()
        self.apply()

        names = {
            profile["name"]
            for profile in self.db.profiles()
        }

        self.assertIn(
            "System (Imported 2)",
            names
        )

    def test_38_payload_not_modified(self):
        before = copy.deepcopy(self.payload)

        self.prepare()

        self.assertEqual(
            self.payload,
            before
        )

    def test_39_no_subprocess_execution(self):
        with patch("subprocess.Popen") as process:
            self.apply()
            process.assert_not_called()


class ImportInterfaceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = (
            QApplication.instance()
            or QApplication([])
        )

    def setUp(self):
        self.db = ArchonDatabase(":memory:")

        self.profile = self.db.create_profile(
            "System"
        )

        self.db.create_command(
            self.profile,
            "Disk usage",
            "df -h",
            "",
            "/tmp"
        )

        self.window = ArchonWindow(self.db)

        self.controller = (
            self.window.import_controller
        )

        self.temp = tempfile.TemporaryDirectory()

        self.path = (
            Path(self.temp.name) / "import.json"
        )

        self.window.export_controller.exporter.write(
            self.path
        )

        self.original_settings = {
            key: settings().value(key)
            for key in settings().allKeys()
        }

    def tearDown(self):
        self.window.close()
        self.app.processEvents()

        store = settings()

        for key in store.allKeys():
            if key not in self.original_settings:
                store.remove(key)

        for key, value in (
            self.original_settings.items()
        ):
            store.setValue(key, value)

        store.sync()

        self.temp.cleanup()

    def test_40_import_button(self):
        self.assertEqual(
            self.controller.button.text(),
            "Import"
        )

    def test_41_cancel_file_selection(self):
        with patch(
            "archon_import.QFileDialog.getOpenFileName",
            return_value=("", "")
        ):
            self.assertFalse(
                self.controller.choose_file()
            )

    def test_42_cancel_preview(self):
        with patch.object(
            ImportPreview,
            "exec",
            return_value=QDialog.DialogCode.Rejected
        ):
            self.assertFalse(
                self.controller.import_file(self.path)
            )

        self.assertEqual(
            len(self.db.profiles()),
            1
        )

    def test_43_confirm_import(self):
        with patch.object(
            ImportPreview,
            "exec",
            return_value=QDialog.DialogCode.Accepted
        ):
            with patch(
                "archon_import.QMessageBox.information"
            ):
                self.assertTrue(
                    self.controller.import_file(self.path)
                )

        self.assertEqual(
            len(self.db.profiles()),
            2
        )

    def test_44_export_preserved(self):
        self.assertIsNotNone(
            self.window.export_controller
        )

    def test_45_search_preserved(self):
        self.assertIsNotNone(
            self.window.command_search
        )

    def test_46_history_preserved(self):
        self.assertIsNotNone(
            self.window.command_controller.history
        )

    def test_47_terminal_preserved(self):
        self.assertIsNotNone(
            self.window.command_controller.terminal
        )

    def test_48_version(self):
        self.assertIn(
            "1.1.0",
            self.window.windowTitle()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
