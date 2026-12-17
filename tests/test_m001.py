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

from archon_database import ArchonDatabase
from BlueCore_Archon import ArchonWindow

from PyQt6.QtWidgets import QApplication


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "test.db"
        self.db = ArchonDatabase(self.path)

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def test_01_empty_database(self):
        self.assertEqual(len(self.db.profiles()), 0)

    def test_02_create_profile(self):
        profile_id = self.db.create_profile("System")
        self.assertGreater(profile_id, 0)

    def test_03_profile_name(self):
        self.db.create_profile("System")
        self.assertEqual(
            self.db.profiles()[0]["name"],
            "System"
        )

    def test_04_trim_name(self):
        self.db.create_profile("  Linux  ")
        self.assertEqual(
            self.db.profiles()[0]["name"],
            "Linux"
        )

    def test_05_empty_name_rejected(self):
        with self.assertRaises(ValueError):
            self.db.create_profile("   ")

    def test_06_duplicate_rejected(self):
        self.db.create_profile("System")

        with self.assertRaises(sqlite3.IntegrityError):
            self.db.create_profile("System")

    def test_07_case_insensitive_duplicate(self):
        self.db.create_profile("System")

        with self.assertRaises(sqlite3.IntegrityError):
            self.db.create_profile("system")

    def test_08_rename(self):
        profile_id = self.db.create_profile("Old")
        self.db.rename_profile(profile_id, "New")
        self.assertEqual(
            self.db.profiles()[0]["name"],
            "New"
        )

    def test_09_delete(self):
        profile_id = self.db.create_profile("Delete")
        self.db.delete_profile(profile_id)
        self.assertEqual(len(self.db.profiles()), 0)

    def test_10_duplicate_profile(self):
        profile_id = self.db.create_profile("Original")
        new_id = self.db.duplicate_profile(
            profile_id,
            "Copy"
        )
        self.assertNotEqual(profile_id, new_id)
        self.assertEqual(len(self.db.profiles()), 2)

    def test_11_search(self):
        self.db.create_profile("System")
        self.db.create_profile("Network")
        self.assertEqual(
            self.db.profiles("sys")[0]["name"],
            "System"
        )

    def test_12_sorting(self):
        self.db.create_profile("Zulu")
        self.db.create_profile("Alpha")

        self.assertEqual(
            self.db.profiles()[0]["name"],
            "Alpha"
        )

    def test_13_persistence(self):
        self.db.create_profile("Persistent")
        self.db.close()
        self.db = ArchonDatabase(self.path)

        self.assertEqual(
            self.db.profiles()[0]["name"],
            "Persistent"
        )

    def test_14_command_cascade(self):
        profile_id = self.db.create_profile("System")

        with self.db.connection:
            self.db.connection.execute(
                """
                INSERT INTO commands(profile_id, name, command)
                VALUES (?, ?, ?)
                """,
                (profile_id, "Kernel", "uname -a")
            )

        self.db.delete_profile(profile_id)

        count = self.db.connection.execute(
            "SELECT COUNT(*) FROM commands"
        ).fetchone()[0]

        self.assertEqual(count, 0)

    def test_15_duplicate_commands(self):
        profile_id = self.db.create_profile("Original")

        with self.db.connection:
            self.db.connection.execute(
                """
                INSERT INTO commands(profile_id, name, command)
                VALUES (?, ?, ?)
                """,
                (profile_id, "Disk usage", "df -h")
            )

        new_id = self.db.duplicate_profile(
            profile_id,
            "Copy"
        )

        self.assertEqual(
            self.db.commands(new_id)[0]["command"],
            "df -h"
        )

    def test_16_invalid_source(self):
        with self.assertRaises(ValueError):
            self.db.duplicate_profile(9999, "Invalid")

        self.assertEqual(len(self.db.profiles()), 0)

    def test_17_name_length(self):
        with self.assertRaises(ValueError):
            self.db.create_profile("X" * 101)

    def test_18_invalid_rename(self):
        with self.assertRaises(ValueError):
            self.db.rename_profile(9999, "Missing")

    def test_19_duplicate_rollback(self):
        profile_id = self.db.create_profile("Original")
        self.db.create_profile("Existing")

        with self.assertRaises(sqlite3.IntegrityError):
            self.db.duplicate_profile(
                profile_id,
                "Existing"
            )

        self.assertEqual(len(self.db.profiles()), 2)


class InterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.db = ArchonDatabase(":memory:")
        self.window = ArchonWindow(self.db)

    def tearDown(self):
        self.window.close()

    def test_20_window_title(self):
        self.assertIn(
            "BlueCore Archon",
            self.window.windowTitle()
        )

    def test_21_empty_profile_list(self):
        self.assertEqual(
            self.window.profile_list.count(),
            0
        )

    def test_22_empty_selection_controls(self):
        self.assertFalse(
            self.window.rename_button.isEnabled()
        )

    def test_23_profile_display(self):
        self.db.create_profile("Linux")
        self.window.refresh_profiles()

        self.assertEqual(
            self.window.profile_list.count(),
            1
        )

    def test_24_profile_selection(self):
        self.db.create_profile("Linux")
        self.window.refresh_profiles()

        self.assertEqual(
            self.window.workspace_heading.text(),
            "Linux"
        )

    def test_25_search_filter(self):
        self.db.create_profile("System")
        self.db.create_profile("Network")
        self.window.refresh_profiles()
        self.window.search.setText("net")

        self.assertEqual(
            self.window.profile_list.count(),
            1
        )

    def test_26_output_logging(self):
        self.window.log("Test message")

        self.assertIn(
            "Test message",
            self.window.output.toPlainText()
        )

    def test_27_clear_output(self):
        self.window.clear_output()

        self.assertEqual(
            self.window.output.toPlainText(),
            ""
        )

    def test_28_selected_controls(self):
        self.db.create_profile("System")
        self.window.refresh_profiles()

        self.assertTrue(
            self.window.rename_button.isEnabled()
        )

    def test_29_command_table(self):
        profile_id = self.db.create_profile("System")

        with self.db.connection:
            self.db.connection.execute(
                """
                INSERT INTO commands(profile_id, name, command)
                VALUES (?, ?, ?)
                """,
                (profile_id, "Kernel", "uname -a")
            )

        self.window.refresh_profiles()

        self.assertEqual(
            self.window.command_table.rowCount(),
            1
        )

    def test_30_selection_preserved(self):
        self.db.create_profile("Alpha")
        profile_id = self.db.create_profile("Beta")

        self.window.refresh_profiles(profile_id)
        self.window.refresh_profiles()

        self.assertEqual(
            self.window.selected_profile()[0],
            profile_id
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
