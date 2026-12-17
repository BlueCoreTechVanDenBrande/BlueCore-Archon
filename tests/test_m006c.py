import os
import sys
import unittest

from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from archon_search import matches_search
from archon_database import ArchonDatabase
from BlueCore_Archon import ArchonWindow


class SearchMatchingTests(unittest.TestCase):

    def test_01_empty_query(self):
        self.assertTrue(
            matches_search(["Disk usage"], "")
        )

    def test_02_exact_name(self):
        self.assertTrue(
            matches_search(["Disk usage"], "Disk usage")
        )

    def test_03_partial_name(self):
        self.assertTrue(
            matches_search(["Disk usage"], "disk")
        )

    def test_04_case_insensitive(self):
        self.assertTrue(
            matches_search(["Disk usage"], "DISK")
        )

    def test_05_command_arguments(self):
        self.assertTrue(
            matches_search(["Disk usage", "df -h"], "-h")
        )

    def test_06_description(self):
        self.assertTrue(
            matches_search(
                ["Disk usage", "Display disk space"],
                "space"
            )
        )

    def test_07_multiple_terms(self):
        self.assertTrue(
            matches_search(
                ["Disk usage", "df -h"],
                "disk df"
            )
        )

    def test_08_missing_term(self):
        self.assertFalse(
            matches_search(
                ["Disk usage"], "disk network"
            )
        )

    def test_09_whitespace(self):
        self.assertTrue(
            matches_search(
                ["Disk usage"], "   disk   usage "
            )
        )

    def test_10_none_value(self):
        self.assertTrue(
            matches_search([None, "Disk"], "disk")
        )

    def test_11_literal_characters(self):
        self.assertTrue(
            matches_search(
                ['ls "{directory}"'],
                "{directory}"
            )
        )

    def test_12_unicode(self):
        self.assertTrue(
            matches_search(["Straße"], "STRASSE")
        )


class SearchInterfaceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = (
            QApplication.instance()
            or QApplication([])
        )

    def setUp(self):
        self.db = ArchonDatabase(":memory:")

        self.profile = self.db.create_profile("System")

        self.disk = self.db.create_command(
            self.profile,
            "Disk usage",
            "df -h",
            "Display disk space"
        )

        self.directory = self.db.create_command(
            self.profile,
            "List directory",
            "ls -lah",
            "Display directory contents"
        )

        self.other = self.db.create_profile("Other")

        self.other_command = self.db.create_command(
            self.other,
            "Current location",
            "pwd"
        )

        self.window = ArchonWindow(self.db)

        self.window.reveal_profile(self.profile)

        self.search = self.window.command_search
        self.view = self.window.command_button_view

        self.app.processEvents()

    def tearDown(self):
        self.app.processEvents()

        if not getattr(
            self.window,
            "_archon_closing",
            False
        ):
            self.window.close()

        self.app.processEvents()

    def visible_ids(self):
        return {
            command_id
            for command_id, name
            in self.view.command_rows()
        }

    def test_13_search_exists(self):
        self.assertIsNotNone(self.search)

    def test_14_initial_count(self):
        self.assertEqual(
            self.search.counter.text(), "2 / 2"
        )

    def test_15_filter_name(self):
        self.search.input.setText("disk")

        self.assertEqual(
            self.visible_ids(), {self.disk}
        )

    def test_16_filter_arguments(self):
        self.search.input.setText("-lah")

        self.assertEqual(
            self.visible_ids(), {self.directory}
        )

    def test_17_filter_description(self):
        self.search.input.setText("contents")

        self.assertEqual(
            self.visible_ids(), {self.directory}
        )

    def test_18_no_results(self):
        self.search.input.setText("unmatched")

        self.assertEqual(
            self.visible_ids(), set()
        )

    def test_19_matching_counter(self):
        self.search.input.setText("disk")

        self.assertEqual(
            self.search.counter.text(), "1 / 2"
        )

    def test_20_clear_search(self):
        self.search.input.setText("disk")
        self.search.clear()

        self.assertEqual(
            self.visible_ids(),
            {self.disk, self.directory}
        )

    def test_21_favorites_filter(self):
        self.window.favorites.database.add(
            self.disk
        )

        self.search.favorites_only.setChecked(True)

        self.assertEqual(
            self.visible_ids(), {self.disk}
        )

    def test_22_combined_filter(self):
        self.window.favorites.database.add(
            self.disk
        )

        self.search.favorites_only.setChecked(True)
        self.search.input.setText("directory")

        self.assertEqual(
            self.visible_ids(), set()
        )

    def test_23_clear_favorites_filter(self):
        self.search.favorites_only.setChecked(True)
        self.search.clear()

        self.assertFalse(
            self.search.favorites_only.isChecked()
        )

    def test_24_grid_filter(self):
        self.view.set_view(1)
        self.search.input.setText("disk")

        self.assertEqual(
            set(self.view.buttons),
            {self.disk}
        )

    def test_25_list_filter(self):
        self.view.set_view(0)
        self.search.input.setText("disk")

        hidden = sum(
            self.window.command_table.isRowHidden(row)
            for row in range(
                self.window.command_table.rowCount()
            )
        )

        self.assertEqual(hidden, 1)

    def test_26_hidden_selection_cleared(self):
        self.view.select_command(self.disk)
        self.search.input.setText("directory")

        self.assertIsNone(
            self.window.command_controller.selected_command()
        )

    def test_27_visible_selection_preserved(self):
        self.view.select_command(self.disk)
        self.search.input.setText("disk")

        self.assertEqual(
            self.window.command_controller
            .selected_command()["id"],
            self.disk
        )

    def test_28_reveal_hidden_command(self):
        self.search.input.setText("disk")

        self.assertTrue(
            self.view.select_command(self.directory)
        )

        self.assertFalse(self.search.active())

    def test_29_profile_switch(self):
        self.search.input.setText("disk")
        self.window.reveal_profile(self.other)

        self.assertEqual(
            self.visible_ids(), set()
        )

        self.search.clear()

        self.assertEqual(
            self.visible_ids(),
            {self.other_command}
        )

    def test_30_original_records_preserved(self):
        self.search.input.setText("unmatched")

        self.assertEqual(
            len(self.db.commands(self.profile)), 2
        )

    def test_31_favorite_removal_refresh(self):
        self.window.favorites.database.add(
            self.disk
        )

        self.search.favorites_only.setChecked(True)

        self.window.favorites.toggle(self.disk)

        self.assertEqual(
            self.visible_ids(), set()
        )

    def test_32_favorite_navigation(self):
        self.search.input.setText("disk")

        self.assertTrue(
            self.window.favorites.select_command(
                self.directory
            )
        )

        self.assertFalse(self.search.active())

    def test_33_history_preserved(self):
        self.assertIsNotNone(
            self.window.command_controller.history
        )

    def test_34_terminal_preserved(self):
        self.assertIsNotNone(
            self.window.command_controller.terminal
        )

    def test_35_version(self):
        self.assertIn(
            "1.1.0",
            self.window.windowTitle()
        )

    def test_36_pending_refresh_after_close(self):
        self.search.favorites_only.setChecked(True)

        QTimer.singleShot(
            0, self.view.refresh
        )

        self.window.close()

        self.assertTrue(
            self.window._archon_closing
        )

        with patch.object(
            self.window.command_controller,
            "update_controls"
        ) as update:

            self.app.processEvents()

            self.search.apply()
            self.view.refresh()

            update.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
