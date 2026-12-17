import sqlite3
import unittest
from unittest.mock import Mock

from PyQt6.QtWidgets import QApplication

from archon_workflows import (
    WorkflowDatabase,
    WorkflowDialog,
    STEP_LIST_MIN_HEIGHT,
    STEP_TIMEOUT_MS,
    TASKS,
)


class M016BWorkflowPolishTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = (
            QApplication.instance()
            or QApplication([])
        )

    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row

        self.database = WorkflowDatabase(
            self.connection
        )

        self.database.create(
            "Presentation test",
            ["Current user", "Kernel version"]
        )

        self.dialog = WorkflowDialog(
            None,
            self.database
        )

    def tearDown(self):
        self.dialog.running = False
        self.dialog.dirty = False
        self.dialog.timeout.stop()
        self.dialog.close()
        self.dialog.deleteLater()
        self.app.processEvents()
        self.connection.close()

    def prepare_step(self):
        dialog = self.dialog

        dialog.pending_steps = ["Current user"]
        dialog.current_step = 0
        dialog.running = True
        dialog.cancelled = False
        dialog.output.clear()

        dialog.process = Mock()
        dialog.timeout = Mock()

        return dialog

    def test_01_ordered_list_minimum_height(self):
        self.assertEqual(
            STEP_LIST_MIN_HEIGHT,
            140
        )

        self.assertEqual(
            self.dialog.steps.minimumHeight(),
            140
        )

    def test_02_existing_steps_preserved(self):
        self.assertEqual(
            self.dialog.step_names(),
            ["Current user", "Kernel version"]
        )

    def test_03_command_heading_ends_with_newline(self):
        dialog = self.prepare_step()
        dialog.next_step()

        self.assertTrue(
            dialog.output.toPlainText().endswith(
                "$ id\n"
            )
        )

    def test_04_process_output_on_separate_line(self):
        dialog = self.prepare_step()
        dialog.next_step()

        dialog.process.readAllStandardOutput.return_value = (
            b"uid=1000(test)\n"
        )

        dialog.read_output()

        self.assertIn(
            "$ id\nuid=1000(test)\n",
            dialog.output.toPlainText()
        )

    def test_05_process_arguments_unchanged(self):
        dialog = self.prepare_step()
        dialog.next_step()

        arguments = TASKS["Current user"]

        dialog.process.start.assert_called_once_with(
            arguments[0],
            list(arguments[1:])
        )

    def test_06_timeout_unchanged(self):
        dialog = self.prepare_step()
        dialog.next_step()

        dialog.timeout.start.assert_called_once_with(
            STEP_TIMEOUT_MS
        )

    def test_07_streamed_output_preserved(self):
        dialog = self.prepare_step()
        dialog.next_step()

        dialog.process.readAllStandardOutput.side_effect = [
            b"first ",
            b"second\n",
        ]

        dialog.read_output()
        dialog.read_output()

        self.assertIn(
            "$ id\nfirst second\n",
            dialog.output.toPlainText()
        )


if __name__ == "__main__":
    unittest.main()
