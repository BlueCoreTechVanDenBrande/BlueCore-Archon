import os
import sys
import unittest
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QProcess
from archon_database import ArchonDatabase
from archon_process import format_duration
from BlueCore_Archon import ArchonWindow


class DurationTests(unittest.TestCase):
    def test_01_zero(self):
        self.assertEqual(
            format_duration(0), "00:00:00"
        )

    def test_02_seconds(self):
        self.assertEqual(
            format_duration(25), "00:00:25"
        )

    def test_03_minutes(self):
        self.assertEqual(
            format_duration(125), "00:02:05"
        )

    def test_04_hours(self):
        self.assertEqual(
            format_duration(3661), "01:01:01"
        )

    def test_05_negative(self):
        self.assertEqual(
            format_duration(-1), "00:00:00"
        )


class ProcessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.db = ArchonDatabase(":memory:")
        self.window = ArchonWindow(self.db)
        self.controller = self.window.command_controller
        self.monitor = self.controller.monitor
        self.process = self.controller.process

    def tearDown(self):
        self.window.close()

    def start(self, program, arguments):
        self.monitor.prepare()
        self.process.start(program, arguments)
        self.assertTrue(
            self.process.waitForStarted(3000)
        )

    def add_record(self):
        profile = self.db.create_profile("System")
        cid = self.db.create_command(
            profile, "Test", "printf ARCHON_TEST"
        )
        self.window.refresh_profiles(profile)
        self.controller.refresh(cid)
        return profile, cid

    def test_06_initial_status(self):
        self.assertEqual(
            self.monitor.status.text(),
            "Process: Idle"
        )

    def test_07_initial_stop_disabled(self):
        self.assertFalse(
            self.monitor.stop_button.isEnabled()
        )

    def test_08_initial_force_disabled(self):
        self.assertFalse(
            self.monitor.force_button.isEnabled()
        )

    def test_09_output_chunks(self):
        self.window.output.clear()
        self.monitor.append_output("Hello")
        self.monitor.append_output(" World")
        self.assertEqual(
            self.window.output.toPlainText(),
            "Hello World"
        )

    def test_10_output_newlines(self):
        self.window.output.clear()
        self.monitor.append_output("Line 1\n")
        self.monitor.append_output("Line 2\n")
        self.assertEqual(
            self.window.output.toPlainText(),
            "Line 1\nLine 2\n"
        )

    def test_11_unicode_decoder(self):
        decoder = self.monitor.new_decoder()
        data = "€".encode("utf-8")
        first = decoder.decode(data[:1])
        second = decoder.decode(data[1:])
        self.assertEqual(first + second, "€")

    def test_12_prepare(self):
        self.monitor.prepare()
        self.assertTrue(self.monitor.active)
        self.assertTrue(self.monitor.timer.isActive())

    def test_13_running_controls(self):
        self.start("/usr/bin/sleep", ["10"])
        self.assertTrue(
            self.monitor.stop_button.isEnabled()
        )
        self.assertTrue(
            self.monitor.force_button.isEnabled()
        )

    def test_14_normal_completion(self):
        self.start("/usr/bin/sleep", ["0.1"])
        self.assertTrue(
            self.process.waitForFinished(3000)
        )
        self.assertEqual(
            self.monitor.status.text(),
            "Process: Completed"
        )

    def test_15_nonzero_exit(self):
        self.start("/usr/bin/false", [])
        self.assertTrue(
            self.process.waitForFinished(3000)
        )
        self.assertEqual(
            self.monitor.status.text(),
            "Process: Exit code 1"
        )

    def test_16_stop(self):
        self.start("/usr/bin/sleep", ["10"])
        self.monitor.stop()

        if self.controller.busy():
            self.assertTrue(
                self.process.waitForFinished(3000)
            )

        self.assertEqual(
            self.monitor.status.text(),
            "Process: Stopped"
        )

    def test_17_finished_controls(self):
        self.start("/usr/bin/sleep", ["0.1"])
        self.assertTrue(
            self.process.waitForFinished(3000)
        )
        self.assertFalse(
            self.monitor.stop_button.isEnabled()
        )
        self.assertFalse(
            self.monitor.force_button.isEnabled()
        )

    def test_18_failed_start(self):
        self.monitor.prepare()
        self.process.start(
            "/nonexistent/archon_test_executable", []
        )
        self.assertFalse(
            self.process.waitForStarted(3000)
        )
        self.assertEqual(
            self.monitor.status.text(),
            "Process: Failed to start"
        )

    def test_19_duration_recorded(self):
        self.start("/usr/bin/sleep", ["0.1"])
        self.assertTrue(
            self.process.waitForFinished(3000)
        )
        self.assertGreater(
            self.monitor.last_duration, 0
        )
        self.assertFalse(
            self.monitor.timer.isActive()
        )

    def test_20_run_disabled_while_busy(self):
        self.add_record()
        self.start("/usr/bin/sleep", ["10"])
        self.assertFalse(
            self.controller.buttons[4].isEnabled()
        )

    def test_21_run_restored(self):
        self.add_record()
        self.start("/usr/bin/sleep", ["0.1"])
        self.assertTrue(
            self.process.waitForFinished(3000)
        )
        self.assertTrue(
            self.controller.buttons[4].isEnabled()
        )

    def test_22_profile_refresh_controls(self):
        profile, _ = self.add_record()
        self.db.rename_profile(profile, "Renamed")
        self.window.refresh_profiles(profile)

        self.assertIsNone(
            self.controller.selected_command()
        )

        for button in self.controller.buttons[1:]:
            self.assertFalse(button.isEnabled())

    def test_23_profile_command_preserved(self):
        profile, cid = self.add_record()
        self.db.rename_profile(profile, "Renamed")
        self.window.refresh_profiles(profile)
        self.controller.refresh(cid)

        self.assertEqual(
            self.controller.selected_command()["id"],
            cid
        )

    def test_24_shutdown(self):
        self.start("/usr/bin/sleep", ["10"])
        self.monitor.shutdown()
        self.assertFalse(self.controller.busy())

    def test_25_version(self):
        self.assertIn(
            "1.1.0",
            self.window.windowTitle()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
