import os
import sys
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtCore import QProcess, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import (
    QApplication,
    QMessageBox,
)

from BlueCore_Archon import ArchonWindow
from archon_database import ArchonDatabase
from archon_quick_command import (
    QUICK_COMMAND_NAME,
    MAX_COMMAND_LENGTH,
    MAX_DIRECTORY_LENGTH,
)


YES = QMessageBox.StandardButton.Yes
NO = QMessageBox.StandardButton.No


class QuickCommandTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.db = ArchonDatabase(":memory:")
        self.window = ArchonWindow(self.db)
        self.bar = self.window.quick_command
        self.controller = self.window.command_controller

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    def wait_for_completion(self):
        for _ in range(500):
            self.app.processEvents()

            if not self.controller.busy():
                self.app.processEvents()
                return

            QTest.qWait(10)

        self.fail("Process did not complete.")

    def run_quick(self, command, directory=""):
        self.bar.command.setText(command)
        self.bar.directory.setText(directory)

        with patch(
            "archon_commands.QMessageBox.question",
            return_value=YES
        ):
            self.bar.execute()

        self.wait_for_completion()

    def test_interface_exists(self):
        self.assertIsNotNone(self.bar)

    def test_initial_command_empty(self):
        self.assertEqual(
            self.bar.command.text(), ""
        )

    def test_initial_directory_empty(self):
        self.assertEqual(
            self.bar.directory.text(), ""
        )

    def test_empty_command_disables_run(self):
        self.assertFalse(
            self.bar.run_button.isEnabled()
        )

    def test_whitespace_disables_run(self):
        self.bar.command.setText("   ")

        self.assertFalse(
            self.bar.run_button.isEnabled()
        )

    def test_command_enables_run(self):
        self.bar.command.setText("printf Archon")

        self.assertTrue(
            self.bar.run_button.isEnabled()
        )

    def test_no_profile_required(self):
        self.assertIsNone(
            self.window.selected_profile()
        )

        self.bar.command.setText("printf Archon")

        self.assertTrue(
            self.bar.run_button.isEnabled()
        )

    def test_command_length_limit(self):
        self.assertEqual(
            self.bar.command.maxLength(),
            MAX_COMMAND_LENGTH
        )

    def test_directory_length_limit(self):
        self.assertEqual(
            self.bar.directory.maxLength(),
            MAX_DIRECTORY_LENGTH
        )

    def test_clear_disables_run(self):
        self.bar.command.setText("printf Archon")
        self.bar.command.clear()

        self.assertFalse(
            self.bar.run_button.isEnabled()
        )

    def test_empty_execute_does_nothing(self):
        with patch.object(
            self.controller,
            "execute_record"
        ) as execute:
            self.bar.execute()
            execute.assert_not_called()

    def test_record_name(self):
        self.bar.command.setText("printf Archon")

        with patch.object(
            self.controller,
            "execute_record"
        ) as execute:
            self.bar.execute()

        record = execute.call_args.args[0]

        self.assertEqual(
            record["name"],
            QUICK_COMMAND_NAME
        )

    def test_record_command(self):
        self.bar.command.setText("printf Archon")

        with patch.object(
            self.controller,
            "execute_record"
        ) as execute:
            self.bar.execute()

        self.assertEqual(
            execute.call_args.args[0]["command"],
            "printf Archon"
        )

    def test_record_directory(self):
        self.bar.command.setText("pwd")
        self.bar.directory.setText("/tmp")

        with patch.object(
            self.controller,
            "execute_record"
        ) as execute:
            self.bar.execute()

        self.assertEqual(
            execute.call_args.args[0][
                "working_directory"
            ],
            "/tmp"
        )

    def test_browse_directory(self):
        with patch(
            "archon_quick_command."
            "QFileDialog.getExistingDirectory",
            return_value="/tmp"
        ):
            self.bar.browse_directory()

        self.assertEqual(
            self.bar.directory.text(), "/tmp"
        )

    def test_browse_cancel_preserves_directory(self):
        self.bar.directory.setText("/tmp")

        with patch(
            "archon_quick_command."
            "QFileDialog.getExistingDirectory",
            return_value=""
        ):
            self.bar.browse_directory()

        self.assertEqual(
            self.bar.directory.text(), "/tmp"
        )

    def test_execution_confirmation(self):
        self.bar.command.setText("printf Archon")

        with patch(
            "archon_commands.QMessageBox.question",
            return_value=NO
        ) as question:
            self.bar.execute()

        question.assert_called_once()

        self.assertFalse(
            self.controller.busy()
        )

    def test_cancel_creates_no_history(self):
        self.bar.command.setText("printf Archon")

        with patch(
            "archon_commands.QMessageBox.question",
            return_value=NO
        ):
            self.bar.execute()

        self.assertEqual(
            self.controller.history.database.count(),
            0
        )

    def test_real_execution(self):
        self.run_quick(
            "printf ARCHON_M011_TEST"
        )

        self.assertIn(
            "ARCHON_M011_TEST",
            self.window.output.toPlainText()
        )

        self.assertEqual(
            self.controller.monitor.status.text(),
            "Process: Completed"
        )

    def test_history_name(self):
        self.run_quick("printf Archon")

        record = (
            self.controller.history.database.records()[0]
        )

        self.assertEqual(
            record["command_name"],
            QUICK_COMMAND_NAME
        )

    def test_history_completion(self):
        self.run_quick("printf Archon")

        record = (
            self.controller.history.database.records()[0]
        )

        self.assertEqual(
            record["status"], "Completed"
        )

        self.assertEqual(
            record["exit_code"], 0
        )

    def test_default_directory(self):
        self.run_quick("pwd")

        record = (
            self.controller.history.database.records()[0]
        )

        self.assertEqual(
            record["working_directory"],
            str(Path.home())
        )

    def test_custom_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            self.run_quick("pwd", temp)

            record = (
                self.controller.history.database.records()[0]
            )

            self.assertEqual(
                record["working_directory"],
                temp
            )

    def test_invalid_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            missing = str(
                Path(temp) / "missing"
            )

            self.bar.command.setText("pwd")
            self.bar.directory.setText(missing)

            with patch.object(
                self.window,
                "show_error"
            ) as error:
                self.bar.execute()

            error.assert_called_once()

            self.assertFalse(
                self.controller.busy()
            )

    def test_invalid_quoting(self):
        self.bar.command.setText(
            'printf "unfinished'
        )

        with patch.object(
            self.window,
            "show_error"
        ) as error:
            self.bar.execute()

        error.assert_called_once()

    def test_no_profile_created(self):
        self.run_quick("printf Archon")

        self.assertEqual(
            len(self.db.profiles()), 0
        )

    def test_saved_commands_preserved(self):
        profile = self.db.create_profile("Existing")

        cid = self.db.create_command(
            profile,
            "Existing command",
            "printf Existing"
        )

        self.window.reveal_profile(profile)

        self.run_quick("printf Quick")

        commands = self.db.commands(profile)

        self.assertEqual(len(commands), 1)
        self.assertEqual(commands[0]["id"], cid)

    def test_busy_disables_controls(self):
        self.bar.command.setText("printf Archon")

        with patch.object(
            self.controller,
            "busy",
            return_value=True
        ):
            self.bar.update_controls()

            self.assertFalse(
                self.bar.run_button.isEnabled()
            )

            self.assertFalse(
                self.bar.command.isEnabled()
            )

            self.assertFalse(
                self.bar.directory.isEnabled()
            )

    def test_busy_prevents_execution(self):
        self.bar.command.setText("printf Archon")

        with patch.object(
            self.controller,
            "busy",
            return_value=True
        ), patch.object(
            self.controller,
            "execute_record"
        ) as execute:
            self.bar.execute()

        execute.assert_not_called()

    def test_controls_restore_after_completion(self):
        self.run_quick("printf Archon")

        self.assertTrue(
            self.bar.command.isEnabled()
        )

        self.assertTrue(
            self.bar.run_button.isEnabled()
        )

    def test_enter_key(self):
        self.bar.command.setText("printf Archon")

        with patch.object(
            self.controller,
            "execute_record"
        ) as execute:
            QTest.keyClick(
                self.bar.command,
                Qt.Key.Key_Return
            )

        execute.assert_called_once()

    def test_run_button(self):
        self.bar.command.setText("printf Archon")

        with patch.object(
            self.controller,
            "execute_record"
        ) as execute:
            self.bar.run_button.click()

        execute.assert_called_once()

    def test_failed_executable_history(self):
        with tempfile.TemporaryDirectory() as temp:
            missing = str(
                Path(temp) / "missing-executable"
            )

            self.run_quick(missing)

        record = (
            self.controller.history.database.records()[0]
        )

        self.assertEqual(
            record["status"],
            "Failed to start"
        )

    def test_saved_execution_still_works(self):
        profile = self.db.create_profile("Existing")

        cid = self.db.create_command(
            profile,
            "Saved command",
            "printf SAVED_COMMAND_TEST"
        )

        self.window.reveal_profile(profile)
        self.controller.refresh(cid)

        with patch(
            "archon_commands.QMessageBox.question",
            return_value=YES
        ):
            self.controller.run_command()

        self.wait_for_completion()

        record = (
            self.controller.history.database.records()[0]
        )

        self.assertEqual(
            record["command_name"],
            "Saved command"
        )

        self.assertEqual(
            record["status"],
            "Completed"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
