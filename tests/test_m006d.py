import os
import sys
import unittest

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtWidgets import QApplication, QDialog

from archon_database import ArchonDatabase
from archon_history import HistoryDatabase, HistoryDialog
from archon_history_filters import matches_history
from archon_history_reuse import (
    HistoryReuseDialog,
    review_history_command,
)

from BlueCore_Archon import ArchonWindow


class HistoryMatchingTests(unittest.TestCase):

    def setUp(self):
        self.now = datetime(
            2026, 12, 16, 12, 0,
            tzinfo=timezone.utc
        )

        self.record = {
            "command_name": "Disk usage",
            "command": "df -h",
            "working_directory": "/tmp",
            "status": "Completed",
            "started_at": "2026-12-16T10:00:00+00:00",
            "exit_code": 0,
        }

    def test_01_empty_filter(self):
        self.assertTrue(
            matches_history(self.record)
        )

    def test_02_name(self):
        self.assertTrue(
            matches_history(self.record, "disk")
        )

    def test_03_arguments(self):
        self.assertTrue(
            matches_history(self.record, "-h")
        )

    def test_04_directory(self):
        self.assertTrue(
            matches_history(self.record, "/tmp")
        )

    def test_05_case_insensitive(self):
        self.assertTrue(
            matches_history(self.record, "DISK")
        )

    def test_06_multiple_terms(self):
        self.assertTrue(
            matches_history(self.record, "disk df")
        )

    def test_07_missing_term(self):
        self.assertFalse(
            matches_history(self.record, "unmatched")
        )

    def test_08_status_match(self):
        self.assertTrue(
            matches_history(
                self.record,
                status="Completed"
            )
        )

    def test_09_status_mismatch(self):
        self.assertFalse(
            matches_history(
                self.record,
                status="Failed"
            )
        )

    def test_10_today(self):
        self.assertTrue(
            matches_history(
                self.record,
                date_filter="Today",
                now=self.now
            )
        )

    def test_11_yesterday(self):
        self.record["started_at"] = (
            "2026-12-15T10:00:00+00:00"
        )

        self.assertFalse(
            matches_history(
                self.record,
                date_filter="Today",
                now=self.now
            )
        )

    def test_12_last_seven_days(self):
        self.record["started_at"] = (
            "2026-12-10T10:00:00+00:00"
        )

        self.assertTrue(
            matches_history(
                self.record,
                date_filter="Last 7 days",
                now=self.now
            )
        )

    def test_13_outside_seven_days(self):
        self.record["started_at"] = (
            "2026-12-09T10:00:00+00:00"
        )

        self.assertFalse(
            matches_history(
                self.record,
                date_filter="Last 7 days",
                now=self.now
            )
        )

    def test_14_last_thirty_days(self):
        self.record["started_at"] = (
            "2026-11-17T10:00:00+00:00"
        )

        self.assertTrue(
            matches_history(
                self.record,
                date_filter="Last 30 days",
                now=self.now
            )
        )

    def test_15_outside_thirty_days(self):
        self.record["started_at"] = (
            "2026-11-16T10:00:00+00:00"
        )

        self.assertFalse(
            matches_history(
                self.record,
                date_filter="Last 30 days",
                now=self.now
            )
        )

    def test_16_invalid_date(self):
        self.record["started_at"] = "invalid"

        self.assertFalse(
            matches_history(
                self.record,
                date_filter="Today",
                now=self.now
            )
        )

    def test_17_combined_filters(self):
        self.assertTrue(
            matches_history(
                self.record,
                "disk",
                "Completed",
                "Today",
                self.now
            )
        )

    def test_18_future_date_excluded(self):
        self.record["started_at"] = (
            "2026-12-17T10:00:00+00:00"
        )

        self.assertFalse(
            matches_history(
                self.record,
                date_filter="Last 7 days",
                now=self.now
            )
        )

    def test_19_exit_code(self):
        self.assertTrue(
            matches_history(self.record, "0")
        )

    def test_20_missing_exit_code(self):
        self.record["exit_code"] = None

        self.assertTrue(
            matches_history(self.record, "disk")
        )


class HistoryFilterInterfaceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = (
            QApplication.instance()
            or QApplication([])
        )

    def setUp(self):
        self.db = HistoryDatabase(":memory:")

        self.first = self.db.begin(
            "Disk usage", "df -h", "/tmp"
        )

        self.db.finish(
            self.first, 1, 0, "Completed"
        )

        self.second = self.db.begin(
            "List directory", "ls -lah", "/tmp"
        )

        self.db.finish(
            self.second, 1, 1, "Failed"
        )

        self.dialog = HistoryDialog(
            None, self.db
        )

        self.filters = self.dialog.filters

    def tearDown(self):
        self.dialog.close()
        self.db.close()

    def visible_count(self):
        return sum(
            not self.dialog.table.isRowHidden(row)
            for row in range(
                self.dialog.table.rowCount()
            )
        )

    def test_21_initial_records(self):
        self.assertEqual(
            self.visible_count(), 2
        )

    def test_22_search(self):
        self.filters.search.setText("disk")

        self.assertEqual(
            self.visible_count(), 1
        )

    def test_23_status_filter(self):
        self.filters.status.setCurrentText("Failed")

        self.assertEqual(
            self.visible_count(), 1
        )

    def test_24_combined_filter(self):
        self.filters.search.setText("disk")
        self.filters.status.setCurrentText("Failed")

        self.assertEqual(
            self.visible_count(), 0
        )

    def test_25_clear(self):
        self.filters.search.setText("disk")
        self.filters.status.setCurrentText("Failed")

        self.filters.clear()

        self.assertEqual(
            self.visible_count(), 2
        )

    def test_26_counter(self):
        self.filters.search.setText("disk")

        self.assertIn(
            "Matching 1 of 2",
            self.dialog.summary.text()
        )

    def test_27_copy_disabled(self):
        self.assertFalse(
            self.filters.copy_button.isEnabled()
        )

    def test_28_copy_enabled(self):
        self.dialog.table.selectRow(0)

        self.assertTrue(
            self.filters.copy_button.isEnabled()
        )

    def test_29_copy_command(self):
        self.dialog.table.selectRow(0)

        self.assertTrue(
            self.filters.copy_selected()
        )

        self.assertEqual(
            QApplication.clipboard().text(),
            "ls -lah"
        )

    def test_30_hidden_selection(self):
        self.dialog.table.selectRow(0)

        self.filters.search.setText("disk")

        self.assertIsNone(
            self.filters.selected_record()
        )

    def test_31_refresh_preserves_filter(self):
        self.filters.search.setText("disk")

        self.dialog.refresh()

        self.assertEqual(
            self.visible_count(), 1
        )

    def test_32_records_preserved(self):
        self.filters.search.setText("unmatched")

        self.assertEqual(
            self.db.count(), 2
        )

    def test_33_reuse_requires_profile(self):
        self.dialog.table.selectRow(0)

        self.assertFalse(
            self.filters.reuse_button.isEnabled()
        )

    def test_34_today_filter(self):
        self.filters.date.setCurrentText("Today")

        self.assertEqual(
            self.visible_count(), 2
        )


class HistoryReuseTests(unittest.TestCase):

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

        self.window = ArchonWindow(self.db)

        self.window.reveal_profile(
            self.profile
        )

        self.record = {
            "command_name": "Disk usage",
            "command": "df -h",
            "working_directory": "/tmp",
        }

    def tearDown(self):
        self.window.close()
        self.app.processEvents()

    def test_35_review_fields(self):
        dialog = HistoryReuseDialog(
            self.window,
            self.record,
            "System"
        )

        self.assertEqual(
            dialog.name.text(), "Disk usage"
        )

        self.assertEqual(
            dialog.command.text(), "df -h"
        )

        self.assertEqual(
            dialog.directory.text(), "/tmp"
        )

        dialog.close()

    def test_36_cancel_preserves_database(self):
        with patch.object(
            HistoryReuseDialog,
            "exec",
            return_value=QDialog.DialogCode.Rejected
        ):
            result = review_history_command(
                self.window, self.record
            )

        self.assertFalse(result)

        self.assertEqual(
            len(self.db.commands(self.profile)), 0
        )

    def test_37_save_reviewed_command(self):
        with patch.object(
            HistoryReuseDialog,
            "exec",
            return_value=QDialog.DialogCode.Accepted
        ):
            result = review_history_command(
                self.window, self.record
            )

        self.assertTrue(result)

        commands = self.db.commands(
            self.profile
        )

        self.assertEqual(len(commands), 1)

        self.assertEqual(
            commands[0]["command"], "df -h"
        )

    def test_38_no_automatic_execution(self):
        with patch.object(
            HistoryReuseDialog,
            "exec",
            return_value=QDialog.DialogCode.Accepted
        ):
            with patch.object(
                self.window.command_controller,
                "run_command"
            ) as run:

                review_history_command(
                    self.window, self.record
                )

                run.assert_not_called()

    def test_39_working_directory_preserved(self):
        with patch.object(
            HistoryReuseDialog,
            "exec",
            return_value=QDialog.DialogCode.Accepted
        ):
            review_history_command(
                self.window, self.record
            )

        command = self.db.commands(
            self.profile
        )[0]

        self.assertEqual(
            command["working_directory"], "/tmp"
        )

    def test_40_version(self):
        self.assertIn(
            "1.1.0",
            self.window.windowTitle()
        )

    def test_41_reuse_from_history_dialog(self):
        history = (
            self.window.command_controller
            .history.database
        )

        history.begin(
            "Disk usage", "df -h", "/tmp"
        )

        dialog = HistoryDialog(
            self.window, history
        )

        dialog.table.selectRow(0)

        self.assertTrue(
            dialog.filters.reuse_button.isEnabled()
        )

        self.assertTrue(
            dialog.filters.reuse_selected()
        )

        self.assertEqual(
            dialog.reuse_record["command"],
            "df -h"
        )

    def test_42_search_preserved(self):
        self.assertIsNotNone(
            self.window.command_search
        )

    def test_43_favorites_preserved(self):
        self.assertIsNotNone(
            self.window.favorites
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
