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

from PyQt6.QtCore import QProcess
from PyQt6.QtWidgets import QApplication

from archon_history import (
    HistoryDatabase,
    HistoryDialog,
    format_duration,
    timestamp,
)

from archon_database import ArchonDatabase
from BlueCore_Archon import ArchonWindow


class HistoryDatabaseTests(unittest.TestCase):

    def setUp(self):
        self.db = HistoryDatabase(":memory:")
        self.addCleanup(self.db.close)

    def begin(self):
        return self.db.begin(
            "Disk usage",
            "df -h",
            "/tmp"
        )

    def test_01_empty_database(self):
        self.assertEqual(self.db.count(), 0)

    def test_02_insert_record(self):
        self.begin()
        self.assertEqual(self.db.count(), 1)

    def test_03_command_name(self):
        self.begin()
        self.assertEqual(
            self.db.records()[0]["command_name"],
            "Disk usage"
        )

    def test_04_command_text(self):
        self.begin()
        self.assertEqual(
            self.db.records()[0]["command"],
            "df -h"
        )

    def test_05_working_directory(self):
        self.begin()
        self.assertEqual(
            self.db.records()[0]["working_directory"],
            "/tmp"
        )

    def test_06_running_status(self):
        self.begin()
        self.assertEqual(
            self.db.records()[0]["status"],
            "Running"
        )

    def test_07_start_timestamp(self):
        self.begin()
        self.assertTrue(
            self.db.records()[0]["started_at"]
        )

    def test_08_completed_status(self):
        record = self.begin()

        self.db.finish(
            record, 1.5, 0, "Completed"
        )

        self.assertEqual(
            self.db.records()[0]["status"],
            "Completed"
        )

    def test_09_exit_code(self):
        record = self.begin()

        self.db.finish(
            record, 1, 7, "Failed"
        )

        self.assertEqual(
            self.db.records()[0]["exit_code"], 7
        )

    def test_10_duration(self):
        record = self.begin()

        self.db.finish(
            record, 2.5, 0, "Completed"
        )

        self.assertEqual(
            self.db.records()[0]["duration"], 2.5
        )

    def test_11_finished_timestamp(self):
        record = self.begin()

        self.db.finish(
            record, 1, 0, "Completed"
        )

        self.assertTrue(
            self.db.records()[0]["finished_at"]
        )

    def test_12_failed_start(self):
        record = self.begin()

        self.db.finish(
            record, 0, None, "Failed to start"
        )

        self.assertIsNone(
            self.db.records()[0]["exit_code"]
        )

    def test_13_newest_first(self):
        first = self.begin()
        second = self.begin()

        self.assertEqual(
            self.db.records()[0]["id"],
            second
        )

        self.assertNotEqual(first, second)

    def test_14_record_limit(self):
        for _ in range(5):
            self.begin()

        self.assertEqual(
            len(self.db.records(2)), 2
        )

    def test_15_clear_completed(self):
        record = self.begin()

        self.db.finish(
            record, 1, 0, "Completed"
        )

        self.db.clear()

        self.assertEqual(self.db.count(), 0)

    def test_16_preserve_running(self):
        self.begin()
        self.db.clear()

        self.assertEqual(self.db.count(), 1)

    def test_17_duplicate_completion(self):
        record = self.begin()

        self.db.finish(
            record, 1, 0, "Completed"
        )

        self.db.finish(
            record, 2, 1, "Failed"
        )

        self.assertEqual(
            self.db.records()[0]["status"],
            "Completed"
        )

    def test_18_negative_duration(self):
        record = self.begin()

        self.db.finish(
            record, -1, 0, "Completed"
        )

        self.assertEqual(
            self.db.records()[0]["duration"], 0
        )

    def test_19_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            filename = str(
                Path(folder) / "history.db"
            )

            db = HistoryDatabase(filename)

            record = db.begin(
                "Test", "pwd", "/tmp"
            )

            db.finish(
                record, 1, 0, "Completed"
            )

            db.close()

            reopened = HistoryDatabase(filename)

            try:
                self.assertEqual(
                    reopened.count(), 1
                )

                self.assertEqual(
                    reopened.records()[0]["status"],
                    "Completed"
                )

            finally:
                reopened.close()

    def test_20_duration_format(self):
        self.assertEqual(
            format_duration(3661),
            "01:01:01"
        )

    def test_21_timestamp_format(self):
        self.assertIn("T", timestamp())


class HistoryInterfaceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = (
            QApplication.instance()
            or QApplication([])
        )

    def setUp(self):
        self.db = ArchonDatabase(":memory:")
        self.window = ArchonWindow(self.db)

        self.controller = (
            self.window.command_controller
        )

        self.history = self.controller.history

    def tearDown(self):
        self.window.close()
        self.app.processEvents()

    def test_22_controller_exists(self):
        self.assertIsNotNone(self.history)

    def test_23_database_available(self):
        self.assertIsNotNone(
            self.history.database
        )

    def test_24_history_button(self):
        self.assertEqual(
            self.history.button.text(),
            "History"
        )

    def test_25_history_dialog(self):
        dialog = HistoryDialog(
            self.window,
            self.history.database
        )

        self.assertEqual(
            dialog.table.columnCount(), 7
        )

        dialog.close()

    def test_26_controller_begin(self):
        self.history.begin(
            "Test", "pwd", "/tmp"
        )

        self.assertIsNotNone(
            self.history.record_id
        )

    def test_27_controller_complete(self):
        self.history.begin(
            "Test", "pwd", "/tmp"
        )

        self.history.complete(
            0, QProcess.ExitStatus.NormalExit
        )

        self.assertEqual(
            self.history.database.records()[0]["status"],
            "Completed"
        )

    def test_28_controller_failure(self):
        self.history.begin(
            "Test", "pwd", "/tmp"
        )

        self.history.failed(
            QProcess.ProcessError.FailedToStart
        )

        self.assertEqual(
            self.history.database.records()[0]["status"],
            "Failed to start"
        )

    def test_29_controller_stopped(self):
        self.history.begin(
            "Test", "pwd", "/tmp"
        )

        self.controller.monitor.stop_requested = True

        self.history.complete(
            15, QProcess.ExitStatus.CrashExit
        )

        self.assertEqual(
            self.history.database.records()[0]["status"],
            "Stopped"
        )

    def test_30_controller_force_stopped(self):
        self.history.begin(
            "Test", "pwd", "/tmp"
        )

        self.controller.monitor.force_requested = True

        self.history.complete(
            9, QProcess.ExitStatus.CrashExit
        )

        self.assertEqual(
            self.history.database.records()[0]["status"],
            "Force stopped"
        )

    def test_31_button_view_preserved(self):
        self.assertIsNotNone(
            self.window.command_button_view
        )

    def test_32_terminal_preserved(self):
        self.assertIsNotNone(
            self.controller.terminal
        )

    def test_33_version(self):
        self.assertIn(
            "1.1.0",
            self.window.windowTitle()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
