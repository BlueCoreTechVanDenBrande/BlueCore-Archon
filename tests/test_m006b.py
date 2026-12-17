import os
import sys
import unittest
import tempfile

from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtWidgets import QApplication

from archon_database import ArchonDatabase
from archon_favorites import (
    FavoritesDatabase,
    FavoritesDialog,
)

from BlueCore_Archon import ArchonWindow


class FavoritesDatabaseTests(unittest.TestCase):

    def setUp(self):
        self.db = ArchonDatabase(":memory:")
        self.addCleanup(self.db.close)

        self.favorites = FavoritesDatabase(self.db)

        self.profile = self.db.create_profile("System")

        self.command = self.db.create_command(
            self.profile, "Disk usage", "df -h"
        )

    def test_01_empty(self):
        self.assertEqual(
            self.favorites.count(), 0
        )

    def test_02_add(self):
        self.favorites.add(self.command)

        self.assertEqual(
            self.favorites.count(), 1
        )

    def test_03_contains(self):
        self.favorites.add(self.command)

        self.assertTrue(
            self.favorites.contains(self.command)
        )

    def test_04_not_contains(self):
        self.assertFalse(
            self.favorites.contains(self.command)
        )

    def test_05_duplicate_prevention(self):
        self.favorites.add(self.command)
        self.favorites.add(self.command)

        self.assertEqual(
            self.favorites.count(), 1
        )

    def test_06_remove(self):
        self.favorites.add(self.command)
        self.favorites.remove(self.command)

        self.assertEqual(
            self.favorites.count(), 0
        )

    def test_07_remove_missing(self):
        self.favorites.remove(99999)

        self.assertEqual(
            self.favorites.count(), 0
        )

    def test_08_toggle_add(self):
        self.assertTrue(
            self.favorites.toggle(self.command)
        )

    def test_09_toggle_remove(self):
        self.favorites.add(self.command)

        self.assertFalse(
            self.favorites.toggle(self.command)
        )

    def test_10_invalid_command(self):
        with self.assertRaises(ValueError):
            self.favorites.add(99999)

    def test_11_original_command_preserved(self):
        self.favorites.add(self.command)
        self.favorites.remove(self.command)

        self.assertIsNotNone(
            self.db.get_command(self.command)
        )

    def test_12_no_duplicate_commands(self):
        self.favorites.add(self.command)

        self.assertEqual(
            len(self.db.commands(self.profile)), 1
        )

    def test_13_profile_name(self):
        self.favorites.add(self.command)

        self.assertEqual(
            self.favorites.records()[0]["profile_name"],
            "System"
        )

    def test_14_command_name(self):
        self.favorites.add(self.command)

        self.assertEqual(
            self.favorites.records()[0]["name"],
            "Disk usage"
        )

    def test_15_command_text(self):
        self.favorites.add(self.command)

        self.assertEqual(
            self.favorites.records()[0]["command"],
            "df -h"
        )

    def test_16_cross_profile(self):
        second = self.db.create_profile("Other")

        command = self.db.create_command(
            second, "Directory", "pwd"
        )

        self.favorites.add(self.command)
        self.favorites.add(command)

        self.assertEqual(
            self.favorites.count(), 2
        )

    def test_17_command_delete_cascade(self):
        self.favorites.add(self.command)

        self.db.delete_command(self.command)

        self.assertEqual(
            self.favorites.count(), 0
        )

    def test_18_profile_delete_cascade(self):
        self.favorites.add(self.command)

        self.db.delete_profile(self.profile)

        self.assertEqual(
            self.favorites.count(), 0
        )

    def test_19_command_rename_reflected(self):
        self.favorites.add(self.command)

        self.db.update_command(
            self.command,
            "Storage",
            "df -h"
        )

        self.assertEqual(
            self.favorites.records()[0]["name"],
            "Storage"
        )

    def test_20_profile_rename_reflected(self):
        self.favorites.add(self.command)

        self.db.rename_profile(
            self.profile, "Utilities"
        )

        self.assertEqual(
            self.favorites.records()[0]["profile_name"],
            "Utilities"
        )

    def test_21_profile_duplicate_not_favorited(self):
        self.favorites.add(self.command)

        self.db.duplicate_profile(
            self.profile, "System Copy"
        )

        self.assertEqual(
            self.favorites.count(), 1
        )

    def test_22_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.db"

            db = ArchonDatabase(path)

            profile = db.create_profile("Test")

            command = db.create_command(
                profile, "Directory", "pwd"
            )

            FavoritesDatabase(db).add(command)

            db.close()

            reopened = ArchonDatabase(path)

            try:
                self.assertTrue(
                    FavoritesDatabase(reopened)
                    .contains(command)
                )
            finally:
                reopened.close()


class FavoritesInterfaceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = (
            QApplication.instance()
            or QApplication([])
        )

    def setUp(self):
        self.db = ArchonDatabase(":memory:")

        self.profile = self.db.create_profile("System")

        self.command = self.db.create_command(
            self.profile, "Disk usage", "df -h"
        )

        self.window = ArchonWindow(self.db)

        self.favorites = self.window.favorites

    def tearDown(self):
        self.window.close()
        self.app.processEvents()

    def test_23_controller_exists(self):
        self.assertIsNotNone(self.favorites)

    def test_24_sidebar_button(self):
        self.assertIn(
            "Favorites",
            self.favorites.sidebar_button.text()
        )

    def test_25_count_display(self):
        self.favorites.database.add(self.command)

        self.favorites.update_count()

        self.assertIn(
            "(1)",
            self.favorites.sidebar_button.text()
        )

    def test_26_select_command(self):
        self.assertTrue(
            self.favorites.select_command(self.command)
        )

    def test_27_select_missing(self):
        self.assertFalse(
            self.favorites.select_command(99999)
        )

    def test_28_toggle_button(self):
        self.favorites.select_command(self.command)

        self.assertTrue(
            self.favorites.toggle_button.isEnabled()
        )

    def test_29_toggle_selected(self):
        self.favorites.select_command(self.command)

        self.favorites.toggle_selected()

        self.assertTrue(
            self.favorites.database.contains(
                self.command
            )
        )

    def test_30_dialog_empty(self):
        dialog = FavoritesDialog(self.favorites)

        self.assertEqual(
            dialog.table.rowCount(), 0
        )

        dialog.close()

    def test_31_dialog_populated(self):
        self.favorites.database.add(self.command)

        dialog = FavoritesDialog(self.favorites)

        self.assertEqual(
            dialog.table.rowCount(), 1
        )

        dialog.close()

    def test_32_dialog_remove(self):
        self.favorites.database.add(self.command)

        dialog = FavoritesDialog(self.favorites)

        dialog.table.setCurrentCell(0, 0)
        dialog.table.selectRow(0)

        dialog.remove_selected()

        self.assertEqual(
            self.favorites.database.count(), 0
        )

        self.assertIsNotNone(
            self.db.get_command(self.command)
        )

        dialog.close()

    def test_33_dialog_selection(self):
        self.favorites.database.add(self.command)

        dialog = FavoritesDialog(self.favorites)

        dialog.table.setCurrentCell(0, 0)
        dialog.table.selectRow(0)

        dialog.choose("select")

        self.assertEqual(
            dialog.selected_id,
            self.command
        )

    def test_34_busy_run_blocked(self):
        self.favorites.database.add(self.command)

        dialog = FavoritesDialog(self.favorites)

        dialog.table.setCurrentCell(0, 0)
        dialog.table.selectRow(0)

        with patch.object(
            self.window.command_controller,
            "busy",
            return_value=True
        ):
            dialog.update_controls()

            self.assertFalse(
                dialog.run_button.isEnabled()
            )

        dialog.close()

    def test_35_history_preserved(self):
        self.assertIsNotNone(
            self.window.command_controller.history
        )

    def test_36_button_view_preserved(self):
        self.assertIsNotNone(
            self.window.command_button_view
        )

    def test_37_version(self):
        self.assertIn(
            "1.1.0",
            self.window.windowTitle()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
