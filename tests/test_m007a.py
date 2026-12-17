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

from PyQt6.QtWidgets import QApplication

from archon_database import ArchonDatabase
from archon_favorites import FavoritesDatabase

from archon_appearance import (
    save_appearance,
    load_appearance,
    reset_appearance,
)

from archon_export import (
    ProfileExporter,
    safe_filename,
    profile_filename,
    normalize_export_path,
)

from BlueCore_Archon import ArchonWindow


class ExportFilenameTests(unittest.TestCase):

    def test_01_normal_filename(self):
        self.assertEqual(
            safe_filename("System"),
            "System"
        )

    def test_02_spaces(self):
        self.assertEqual(
            safe_filename("System Tools"),
            "System_Tools"
        )

    def test_03_path_characters(self):
        self.assertNotIn(
            "/",
            safe_filename("../System")
        )

    def test_04_empty_filename(self):
        self.assertEqual(
            safe_filename(""),
            "Profile"
        )

    def test_05_length_limit(self):
        self.assertLessEqual(
            len(safe_filename("a" * 200)),
            100
        )

    def test_06_profile_filename(self):
        self.assertEqual(
            profile_filename("System"),
            "BlueCore_Archon_System.json"
        )

    def test_07_extension_added(self):
        self.assertEqual(
            normalize_export_path("profiles"),
            Path("profiles.json")
        )

    def test_08_extension_preserved(self):
        self.assertEqual(
            normalize_export_path("profiles.json"),
            Path("profiles.json")
        )

    def test_09_uppercase_extension(self):
        self.assertEqual(
            normalize_export_path("profiles.JSON"),
            Path("profiles.JSON")
        )


class ExportDatabaseTests(unittest.TestCase):

    def setUp(self):
        self.db = ArchonDatabase(":memory:")

        self.favorites = FavoritesDatabase(
            self.db
        )

        self.system = self.db.create_profile(
            "System"
        )

        self.other = self.db.create_profile(
            "Other"
        )

        self.disk = self.db.create_command(
            self.system,
            "Disk usage",
            "df -h",
            "Display disk space",
            "/tmp"
        )

        self.directory = self.db.create_command(
            self.system,
            "List directory",
            'ls "{directory}"',
            "List files",
            "/tmp"
        )

        self.favorites.add(self.disk)

        self.appearances = {
            self.disk: {
                "color": "#00ff00",
                "icon": "Disk",
            },
            self.directory: {
                "color": "#142c40",
                "icon": "Folder",
            },
        }

        self.exporter = ProfileExporter(
            self.db,
            self.favorites,
            lambda cid: self.appearances[cid]
        )

        self.temp = tempfile.TemporaryDirectory()

        self.destination = (
            Path(self.temp.name) / "profiles.json"
        )

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def system_record(self):
        return self.exporter.build(
            self.system
        )["profiles"][0]

    def disk_record(self):
        return next(
            command
            for command in self.system_record()["commands"]
            if command["name"] == "Disk usage"
        )

    def directory_record(self):
        return next(
            command
            for command in self.system_record()["commands"]
            if command["name"] == "List directory"
        )

    def test_10_format(self):
        self.assertEqual(
            self.exporter.build()["format"],
            "bluecore-archon"
        )

    def test_11_schema_version(self):
        self.assertEqual(
            self.exporter.build()["schema_version"],
            1
        )

    def test_12_application_version(self):
        self.assertEqual(
            self.exporter.build()["application_version"],
            "1.1.0"
        )

    def test_13_timestamp(self):
        from datetime import datetime

        value = datetime.fromisoformat(
            self.exporter.build()["exported_at"]
        )

        self.assertIsNotNone(value.tzinfo)

    def test_14_all_profiles(self):
        self.assertEqual(
            self.exporter.build()["profile_count"],
            2
        )

    def test_15_single_profile(self):
        self.assertEqual(
            self.exporter.build(self.system)["profile_count"],
            1
        )

    def test_16_all_scope(self):
        self.assertEqual(
            self.exporter.build()["scope"],
            "all_profiles"
        )

    def test_17_single_scope(self):
        self.assertEqual(
            self.exporter.build(self.system)["scope"],
            "single_profile"
        )

    def test_18_command_count(self):
        self.assertEqual(
            self.exporter.build()["command_count"],
            2
        )

    def test_19_profile_name(self):
        self.assertEqual(
            self.system_record()["name"],
            "System"
        )

    def test_20_command_name(self):
        self.assertEqual(
            self.disk_record()["name"],
            "Disk usage"
        )

    def test_21_command_preserved(self):
        self.assertEqual(
            self.disk_record()["command"],
            "df -h"
        )

    def test_22_description_preserved(self):
        self.assertEqual(
            self.disk_record()["description"],
            "Display disk space"
        )

    def test_23_directory_preserved(self):
        self.assertEqual(
            self.disk_record()["working_directory"],
            "/tmp"
        )

    def test_24_variable_template_preserved(self):
        self.assertEqual(
            self.directory_record()["command"],
            'ls "{directory}"'
        )

    def test_25_variable_names(self):
        self.assertIn(
            "directory",
            self.directory_record()["variables"]
        )

    def test_26_no_variables(self):
        self.assertEqual(
            self.disk_record()["variables"],
            []
        )

    def test_27_favorite_preserved(self):
        self.assertTrue(
            self.disk_record()["favorite"]
        )

    def test_28_nonfavorite_preserved(self):
        self.assertFalse(
            self.directory_record()["favorite"]
        )

    def test_29_custom_color(self):
        self.assertEqual(
            self.disk_record()["appearance"]["color"],
            "#00ff00"
        )

    def test_30_custom_icon(self):
        self.assertEqual(
            self.disk_record()["appearance"]["icon"],
            "Disk"
        )

    def test_31_default_color(self):
        self.assertEqual(
            self.directory_record()["appearance"]["color"],
            "#142c40"
        )

    def test_32_empty_profile(self):
        record = self.exporter.build(
            self.other
        )["profiles"][0]

        self.assertEqual(
            record["commands"],
            []
        )

    def test_33_invalid_profile(self):
        with self.assertRaises(ValueError):
            self.exporter.build(999999)

    def test_34_no_database_ids(self):
        self.assertNotIn(
            "id",
            self.system_record()
        )

        self.assertNotIn(
            "id",
            self.disk_record()
        )

    def test_35_no_history(self):
        self.assertNotIn(
            "history",
            self.exporter.build()
        )

    def test_36_write_json(self):
        path, payload = self.exporter.write(
            self.destination
        )

        self.assertEqual(
            json.loads(
                path.read_text(encoding="utf-8")
            ),
            payload
        )

    def test_37_single_profile_file(self):
        path, payload = self.exporter.write(
            self.destination,
            self.system
        )

        self.assertEqual(
            payload["profile_count"],
            1
        )

        self.assertTrue(path.exists())

    def test_38_file_extension(self):
        path, _payload = self.exporter.write(
            Path(self.temp.name) / "export"
        )

        self.assertEqual(path.suffix, ".json")

    def test_39_unicode_preserved(self):
        self.db.create_profile("Système")

        path, _payload = self.exporter.write(
            self.destination
        )

        self.assertIn(
            "Système",
            path.read_text(encoding="utf-8")
        )

    def test_40_atomic_replacement(self):
        self.destination.write_text("old")

        self.exporter.write(
            self.destination
        )

        payload = json.loads(
            self.destination.read_text()
        )

        self.assertEqual(
            payload["profile_count"],
            2
        )

    def test_41_failed_write_preserves_file(self):
        self.destination.write_text("original")

        with patch(
            "archon_export.os.replace",
            side_effect=OSError("Test failure")
        ):
            with self.assertRaises(OSError):
                self.exporter.write(
                    self.destination
                )

        self.assertEqual(
            self.destination.read_text(),
            "original"
        )

    def test_42_no_temporary_files(self):
        self.exporter.write(
            self.destination
        )

        self.assertEqual(
            list(
                Path(self.temp.name).glob(
                    ".archon_export_*"
                )
            ),
            []
        )

    def test_43_failed_write_cleanup(self):
        with patch(
            "archon_export.os.replace",
            side_effect=OSError("Test failure")
        ):
            with self.assertRaises(OSError):
                self.exporter.write(
                    self.destination
                )

        self.assertEqual(
            list(
                Path(self.temp.name).glob(
                    ".archon_export_*"
                )
            ),
            []
        )

    def test_44_database_unchanged(self):
        before = [
            dict(command)
            for command in self.db.commands(self.system)
        ]

        self.exporter.write(
            self.destination
        )

        after = [
            dict(command)
            for command in self.db.commands(self.system)
        ]

        self.assertEqual(before, after)

    def test_45_favorites_unchanged(self):
        self.exporter.write(
            self.destination
        )

        self.assertEqual(
            self.favorites.count(),
            1
        )

    def test_46_no_execution(self):
        with patch(
            "subprocess.Popen"
        ) as process:

            self.exporter.write(
                self.destination
            )

            process.assert_not_called()


class ExportInterfaceTests(unittest.TestCase):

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

        self.command = self.db.create_command(
            self.profile,
            "Disk usage",
            "df -h",
            "Disk information",
            "/tmp"
        )

        self.original_appearance = load_appearance(
            self.command
        )

        save_appearance(
            self.command,
            "#00ff00",
            "Disk"
        )

        self.window = ArchonWindow(self.db)

        self.window.reveal_profile(
            self.profile
        )

        self.controller = (
            self.window.export_controller
        )

        self.temp = tempfile.TemporaryDirectory()

        self.destination = (
            Path(self.temp.name) / "export.json"
        )

    def tearDown(self):
        self.window.close()
        self.app.processEvents()

        reset_appearance(self.command)

        save_appearance(
            self.command,
            self.original_appearance["color"],
            self.original_appearance["icon"]
        )

        self.temp.cleanup()

    def test_47_export_button_exists(self):
        self.assertIsNotNone(
            self.controller.button
        )

    def test_48_export_button_enabled(self):
        self.assertTrue(
            self.controller.button.isEnabled()
        )

    def test_49_selected_action_enabled(self):
        self.assertTrue(
            self.controller.profile_action.isEnabled()
        )

    def test_50_all_action_enabled(self):
        self.assertTrue(
            self.controller.all_action.isEnabled()
        )

    def test_51_real_appearance_export(self):
        payload = self.controller.exporter.build()

        command = payload["profiles"][0]["commands"][0]

        self.assertEqual(
            command["appearance"],
            {
                "color": "#00ff00",
                "icon": "Disk",
            }
        )

    def test_52_cancel_export(self):
        with patch(
            "archon_export.QFileDialog.getSaveFileName",
            return_value=("", "")
        ):
            self.assertFalse(
                self.controller.export_selected()
            )

    def test_53_export_selected(self):
        with patch(
            "archon_export.QFileDialog.getSaveFileName",
            return_value=(
                str(self.destination),
                ""
            )
        ):
            with patch(
                "archon_export.QMessageBox.information"
            ):
                self.assertTrue(
                    self.controller.export_selected()
                )

        payload = json.loads(
            self.destination.read_text()
        )

        self.assertEqual(
            payload["scope"],
            "single_profile"
        )

    def test_54_export_all(self):
        with patch(
            "archon_export.QFileDialog.getSaveFileName",
            return_value=(
                str(self.destination),
                ""
            )
        ):
            with patch(
                "archon_export.QMessageBox.information"
            ):
                self.assertTrue(
                    self.controller.export_all()
                )

        payload = json.loads(
            self.destination.read_text()
        )

        self.assertEqual(
            payload["scope"],
            "all_profiles"
        )

    def test_55_export_does_not_run_command(self):
        with patch.object(
            self.window.command_controller,
            "run_command"
        ) as run:

            with patch(
                "archon_export.QMessageBox.information"
            ):
                self.controller.export_to(
                    self.destination
                )

            run.assert_not_called()

    def test_56_empty_database_controls(self):
        self.db.delete_profile(
            self.profile
        )

        self.window.refresh_profiles()

        self.assertFalse(
            self.controller.button.isEnabled()
        )

    def test_57_search_does_not_limit_export(self):
        self.window.command_search.input.setText(
            "unmatched"
        )

        payload = self.controller.exporter.build()

        self.assertEqual(
            payload["command_count"],
            1
        )

    def test_58_favorites_preserved(self):
        self.window.favorites.database.add(
            self.command
        )

        payload = self.controller.exporter.build()

        self.assertTrue(
            payload["profiles"][0]["commands"][0]["favorite"]
        )

    def test_59_history_preserved(self):
        self.assertIsNotNone(
            self.window.command_controller.history
        )

    def test_60_terminal_preserved(self):
        self.assertIsNotNone(
            self.window.command_controller.terminal
        )

    def test_61_version(self):
        self.assertIn(
            "1.1.0",
            self.window.windowTitle()
        )

    def test_62_appearance_unchanged_after_export(self):
        before = load_appearance(
            self.command
        )

        self.controller.exporter.write(
            self.destination
        )

        self.assertEqual(
            load_appearance(self.command),
            before
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
