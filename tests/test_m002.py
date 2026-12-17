import os
import sys
import sqlite3
import unittest
import tempfile
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QProcess
from archon_database import ArchonDatabase
from archon_commands import validate_command
from BlueCore_Archon import ArchonWindow


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.db = ArchonDatabase(":memory:")
        self.profile = self.db.create_profile("System")

    def tearDown(self):
        self.db.close()

    def create(self):
        return self.db.create_command(
            self.profile, "Kernel", "uname -a"
        )

    def test_01_create(self):
        self.assertGreater(self.create(), 0)

    def test_02_get(self):
        record = self.db.get_command(self.create())
        self.assertEqual(record["command"], "uname -a")

    def test_03_description(self):
        cid = self.db.create_command(
            self.profile, "Disk", "df -h", "Disk usage"
        )
        self.assertEqual(
            self.db.get_command(cid)["description"],
            "Disk usage"
        )

    def test_04_update(self):
        cid = self.create()
        self.db.update_command(cid, "Memory", "free -h")
        self.assertEqual(
            self.db.get_command(cid)["name"], "Memory"
        )

    def test_05_delete(self):
        cid = self.create()
        self.db.delete_command(cid)
        self.assertIsNone(self.db.get_command(cid))

    def test_06_empty_name(self):
        with self.assertRaises(ValueError):
            self.db.create_command(self.profile, "", "df -h")

    def test_07_empty_command(self):
        with self.assertRaises(ValueError):
            self.db.create_command(self.profile, "Disk", "")

    def test_08_invalid_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                validate_command(
                    "Test", "pwd",
                    str(Path(directory) / "missing")
                )

    def test_09_valid_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            result = validate_command(
                "Test", "pwd", directory
            )
            self.assertEqual(result[2], directory)

    def test_10_invalid_profile(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.create_command(9999, "Test", "pwd")

    def test_11_profile_isolation(self):
        self.create()
        other = self.db.create_profile("Other")
        self.assertEqual(len(self.db.commands(other)), 0)

    def test_12_duplicate_profile(self):
        self.create()
        new_id = self.db.duplicate_profile(
            self.profile, "Copy"
        )
        self.assertEqual(
            self.db.commands(new_id)[0]["command"],
            "uname -a"
        )

    def test_13_invalid_update(self):
        with self.assertRaises(ValueError):
            self.db.update_command(9999, "Test", "pwd")

    def test_14_invalid_quoting(self):
        with self.assertRaises(ValueError):
            validate_command("Test", 'echo "unfinished', "")

    def test_15_persistence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "archon.db"
            db = ArchonDatabase(path)
            profile = db.create_profile("Persistent")
            cid = db.create_command(
                profile, "Memory", "free -h"
            )
            db.close()

            db = ArchonDatabase(path)
            try:
                self.assertEqual(
                    db.get_command(cid)["command"], "free -h"
                )
            finally:
                db.close()


class InterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.db = ArchonDatabase(":memory:")
        self.window = ArchonWindow(self.db)
        self.controller = self.window.command_controller

    def tearDown(self):
        self.window.close()

    def add_record(self):
        profile = self.db.create_profile("System")
        cid = self.db.create_command(
            profile, "Test", "printf ARCHON_TEST"
        )
        self.window.refresh_profiles(profile)
        self.controller.refresh(cid)
        return cid

    def test_16_toolbar(self):
        self.assertEqual(len(self.controller.buttons), 5)

    def test_17_empty_profile_controls(self):
        self.assertFalse(
            self.controller.buttons[0].isEnabled()
        )

    def test_18_add_enabled(self):
        self.db.create_profile("System")
        self.window.refresh_profiles()
        self.assertTrue(
            self.controller.buttons[0].isEnabled()
        )

    def test_19_selected_command(self):
        cid = self.add_record()
        self.assertEqual(
            self.controller.selected_command()["id"], cid
        )

    def test_20_run_enabled(self):
        self.add_record()
        self.assertTrue(
            self.controller.buttons[4].isEnabled()
        )

    def test_21_process_output(self):
        process = self.controller.process
        process.start("/usr/bin/printf", ["ARCHON_TEST"])
        self.assertTrue(process.waitForStarted(3000))
        self.assertTrue(process.waitForFinished(3000))
        self.controller.read_output()

        self.assertIn(
            "ARCHON_TEST",
            self.window.output.toPlainText()
        )

    def test_22_process_exit_code(self):
        process = self.controller.process
        process.start("/usr/bin/true", [])
        self.assertTrue(process.waitForStarted(3000))
        self.assertTrue(process.waitForFinished(3000))
        self.assertEqual(process.exitCode(), 0)

    def test_23_duplicate_command(self):
        self.add_record()
        self.controller.duplicate_command()

        profile = self.window.selected_profile()[0]
        self.assertEqual(
            len(self.db.commands(profile)), 2
        )

    def test_24_version(self):
        self.assertIn(
            "1.1.0", self.window.windowTitle()
        )

    def test_25_command_selection_preserved(self):
        cid = self.add_record()
        self.controller.refresh(cid)
        self.assertEqual(
            self.controller.selected_command()["id"], cid
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
