import os
import sys
import time
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtCore import QProcess
from PyQt6.QtWidgets import QApplication, QMessageBox

from BlueCore_Archon import ArchonWindow
from archon_database import ArchonDatabase
from archon_terminal_tabs import MAX_TERMINALS
from archon_output_export import TEXT_FILTER


class TerminalTabTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.db = ArchonDatabase(":memory:")
        self.window = ArchonWindow(self.db)
        self.manager = self.window.terminal_tabs
        self.controller = self.window.command_controller
        self.first = self.manager.sessions[0]

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    def wait_for(self, condition, timeout=5):
        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:
            self.app.processEvents()

            if condition():
                return True

            time.sleep(0.01)

        return condition()

    def execute(self, command):
        record = {
            "name": "Terminal test",
            "command": command,
            "working_directory": "",
            "variable_config": "{}",
        }

        with patch(
            "archon_commands.QMessageBox.question",
            return_value=QMessageBox.StandardButton.Yes
        ):
            self.controller.execute_record(record)

    def test_default_terminal(self):
        self.assertEqual(self.manager.tabs.count(), 1)

    def test_default_name(self):
        self.assertEqual(self.first.name, "Terminal 1")

    def test_original_output_preserved(self):
        self.assertIs(self.window.output, self.first.output)

    def test_add_terminal(self):
        second = self.manager.add_terminal()

        self.assertEqual(self.manager.tabs.count(), 2)
        self.assertEqual(second.name, "Terminal 2")

    def test_new_terminal_selected(self):
        second = self.manager.add_terminal()

        self.assertIs(self.manager.active, second)

    def test_independent_processes(self):
        second = self.manager.add_terminal()

        self.assertIsNot(self.first.process, second.process)

    def test_independent_monitors(self):
        second = self.manager.add_terminal()

        self.assertIsNot(self.first.monitor, second.monitor)

    def test_independent_history_records(self):
        second = self.manager.add_terminal()

        self.assertIsNot(self.first.history, second.history)

    def test_shared_history_database(self):
        second = self.manager.add_terminal()

        self.assertIs(
            self.first.history.database,
            second.history.database
        )

    def test_switch_output(self):
        second = self.manager.add_terminal()

        self.assertIs(self.window.output, second.output)

        self.manager.tabs.setCurrentIndex(0)

        self.assertIs(self.window.output, self.first.output)

    def test_switch_process(self):
        second = self.manager.add_terminal()

        self.assertIs(self.controller.process, second.process)

        self.manager.tabs.setCurrentIndex(0)

        self.assertIs(self.controller.process, self.first.process)

    def test_output_isolation(self):
        self.first.output.setPlainText("First")

        second = self.manager.add_terminal()
        second.output.setPlainText("Second")

        self.assertEqual(self.first.output.toPlainText(), "First")
        self.assertEqual(second.output.toPlainText(), "Second")

    def test_clear_active_only(self):
        self.first.output.setPlainText("First")

        second = self.manager.add_terminal()
        second.output.setPlainText("Second")

        self.window.clear_output()

        self.assertEqual(second.output.toPlainText(), "")
        self.assertEqual(self.first.output.toPlainText(), "First")

    def test_copy_active_only(self):
        second = self.manager.add_terminal()
        second.output.setPlainText("Second")

        self.window.copy_output()

        self.assertEqual(
            QApplication.clipboard().text(),
            "Second"
        )

    def test_export_follows_active(self):
        second = self.manager.add_terminal()

        self.assertIs(
            self.window.output_export.output,
            second.output
        )

    def test_export_active_content(self):
        self.first.output.setPlainText("First")

        second = self.manager.add_terminal()
        second.output.setPlainText("Second")

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "output.txt"

            with patch(
                "archon_output_export.QFileDialog.getSaveFileName",
                return_value=(str(path), TEXT_FILTER)
            ), patch(
                "archon_output_export.QMessageBox.information"
            ):
                self.window.output_export.save_output()

            self.assertEqual(path.read_text(), "Second")

    def test_close_idle_terminal(self):
        self.manager.add_terminal()

        self.assertTrue(self.manager.close_terminal(1))
        self.assertEqual(self.manager.tabs.count(), 1)

    def test_original_cannot_close(self):
        self.assertFalse(self.manager.close_terminal(0))

    def test_terminal_limit(self):
        for _ in range(MAX_TERMINALS - 1):
            self.manager.add_terminal()

        self.assertIsNone(self.manager.add_terminal())
        self.assertEqual(
            self.manager.tabs.count(),
            MAX_TERMINALS
        )

    def test_background_output_routing(self):
        self.manager.add_terminal()

        self.first.monitor.append_output("Background marker")

        self.assertIn(
            "Background marker",
            self.first.output.toPlainText()
        )

        self.assertNotIn(
            "Background marker",
            self.window.output.toPlainText()
        )

    def test_background_log_routing(self):
        second = self.manager.add_terminal()

        self.first.monitor.log_message("First terminal marker")

        self.assertIn(
            "First terminal marker",
            self.first.output.toPlainText()
        )

        self.assertNotIn(
            "First terminal marker",
            second.output.toPlainText()
        )

    def test_real_execution_second_terminal(self):
        second = self.manager.add_terminal()

        self.execute("printf M013_SECOND_MARKER")

        self.assertTrue(
            self.wait_for(
                lambda: not second.busy()
                and not second.monitor.active
            )
        )

        self.assertIn(
            "M013_SECOND_MARKER",
            second.output.toPlainText()
        )

        self.assertNotIn(
            "M013_SECOND_MARKER",
            self.first.output.toPlainText()
        )

    def test_simultaneous_execution(self):
        self.execute("sleep 2")

        self.assertTrue(
            self.wait_for(self.first.busy)
        )

        second = self.manager.add_terminal()

        self.execute("printf M013_PARALLEL_MARKER")

        self.assertTrue(
            self.wait_for(
                lambda: not second.busy()
                and not second.monitor.active
            )
        )

        self.assertIn(
            "M013_PARALLEL_MARKER",
            second.output.toPlainText()
        )

        self.assertTrue(
            self.wait_for(
                lambda: not self.first.busy()
                and not self.first.monitor.active
            )
        )

        records = self.first.history.database.records()

        self.assertEqual(len(records), 2)

        self.assertTrue(
            all(
                record["status"] == "Completed"
                for record in records
            )
        )

    def test_stop_targets_correct_terminal(self):
        self.execute("sleep 30")

        self.assertTrue(
            self.wait_for(
                lambda: self.first.process.state()
                == QProcess.ProcessState.Running
            )
        )

        second = self.manager.add_terminal()

        self.execute("sleep 30")

        self.assertTrue(
            self.wait_for(
                lambda: second.process.state()
                == QProcess.ProcessState.Running
            )
        )

        second.monitor.stop()

        self.assertTrue(
            self.wait_for(lambda: not second.busy())
        )

        self.assertTrue(self.first.busy())

        self.first.monitor.stop()

        self.assertTrue(
            self.wait_for(lambda: not self.first.busy())
        )

    def test_running_terminal_cannot_close(self):
        second = self.manager.add_terminal()

        self.execute("sleep 30")

        self.assertTrue(
            self.wait_for(second.busy)
        )

        with patch(
            "archon_terminal_tabs.QMessageBox.information"
        ):
            self.assertFalse(
                self.manager.close_terminal(1)
            )

        self.assertEqual(self.manager.tabs.count(), 2)

    def test_quick_command_switches_session(self):
        self.execute("sleep 30")

        self.assertTrue(
            self.wait_for(self.first.busy)
        )

        self.manager.add_terminal()

        self.window.quick_command.command.setText("pwd")

        self.assertTrue(
            self.window.quick_command.run_button.isEnabled()
        )

        self.manager.tabs.setCurrentIndex(0)

        self.assertFalse(
            self.window.quick_command.run_button.isEnabled()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
