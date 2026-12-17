import os
import sys
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch, MagicMock

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtWidgets import QApplication

from archon_database import ArchonDatabase
from BlueCore_Archon import ArchonWindow

from archon_terminal import (
    TERMINAL_PROGRAM,
    TERMINAL_TITLE,
    DEFAULT_DIRECTORY,
    terminal_available,
    terminal_arguments,
    open_terminal,
)


class TerminalTests(unittest.TestCase):
    def test_01_terminal_configuration(self):
        self.assertEqual(
            TERMINAL_PROGRAM,
            "qterminal"
        )

    def test_02_terminal_available(self):
        with patch(
            "archon_terminal.shutil.which",
            return_value="/usr/bin/qterminal"
        ):
            self.assertTrue(terminal_available())

    def test_03_terminal_missing(self):
        with patch(
            "archon_terminal.shutil.which",
            return_value=None
        ):
            self.assertFalse(terminal_available())

    def test_04_terminal_executable(self):
        with patch(
            "archon_terminal.shutil.which",
            return_value="/usr/bin/qterminal"
        ):
            args = terminal_arguments("/tmp")

        self.assertEqual(
            args[0],
            "/usr/bin/qterminal"
        )

    def test_05_terminal_title(self):
        with patch(
            "archon_terminal.shutil.which",
            return_value="/usr/bin/qterminal"
        ):
            args = terminal_arguments("/tmp")

        self.assertEqual(
            TERMINAL_TITLE,
            "BlueCore Archon - Terminal"
        )

    def test_06_working_directory(self):
        with patch(
            "archon_terminal.shutil.which",
            return_value="/usr/bin/qterminal"
        ):
            args = terminal_arguments("/tmp")

        self.assertEqual(
            args[1:],
            ["--workdir", "/tmp"]
        )

    def test_07_default_directory(self):
        with patch(
            "archon_terminal.shutil.which",
            return_value="/usr/bin/qterminal"
        ):
            args = terminal_arguments("")

        self.assertEqual(
            args[1:],
            ["--workdir", DEFAULT_DIRECTORY]
        )

    def test_08_directory_spaces(self):
        with tempfile.TemporaryDirectory(
            prefix="Archon Test "
        ) as directory:
            with patch(
                "archon_terminal.shutil.which",
                return_value="/usr/bin/qterminal"
            ):
                args = terminal_arguments(directory)

            self.assertEqual(
                args[1:],
                ["--workdir", directory]
            )

    def test_09_invalid_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = os.path.join(
                directory, "missing"
            )

            with self.assertRaises(ValueError):
                terminal_arguments(missing)

    def test_10_missing_terminal_error(self):
        with patch(
            "archon_terminal.shutil.which",
            return_value=None
        ):
            with self.assertRaises(RuntimeError):
                terminal_arguments("/tmp")

    def test_11_home_expansion(self):
        with patch(
            "archon_terminal.shutil.which",
            return_value="/usr/bin/qterminal"
        ):
            args = terminal_arguments("~")

        self.assertEqual(
            args[1:],
            ["--workdir", str(Path.home())]
        )

    def test_12_hold_terminal(self):
        with patch(
            "archon_terminal.shutil.which",
            return_value="/usr/bin/qterminal"
        ):
            args = terminal_arguments("/tmp")

        self.assertNotIn("--hold", args)

    def test_13_independent_terminal(self):
        with patch(
            "archon_terminal.shutil.which",
            return_value="/usr/bin/qterminal"
        ):
            args = terminal_arguments("/tmp")

        self.assertNotIn("--disable-server", args)

    def test_14_launch(self):
        with patch(
            "archon_terminal.shutil.which",
            return_value="/usr/bin/qterminal"
        ):
            with patch(
                "archon_terminal.subprocess.Popen"
            ) as launch:
                open_terminal("/tmp")

                launch.assert_called_once()

                self.assertEqual(
                    launch.call_args.kwargs["cwd"],
                    "/tmp"
                )

    def test_15_independent_session(self):
        with patch(
            "archon_terminal.shutil.which",
            return_value="/usr/bin/qterminal"
        ):
            with patch(
                "archon_terminal.subprocess.Popen"
            ) as launch:
                open_terminal("/tmp")

                self.assertTrue(
                    launch.call_args.kwargs[
                        "start_new_session"
                    ]
                )


class TerminalInterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = (
            QApplication.instance()
            or QApplication([])
        )

    def setUp(self):
        self.db = ArchonDatabase(":memory:")
        self.window = ArchonWindow(self.db)

    def tearDown(self):
        self.window.close()

    def test_16_controller_exists(self):
        self.assertIsNotNone(
            self.window.command_controller.terminal
        )

    def test_17_terminal_button(self):
        terminal = (
            self.window.command_controller.terminal
        )

        self.assertEqual(
            terminal.button.text(),
            "Open Terminal"
        )

    def test_18_available_button(self):
        terminal = (
            self.window.command_controller.terminal
        )

        with patch(
            "archon_terminal.terminal_available",
            return_value=True
        ):
            terminal.update_controls()

        self.assertTrue(
            terminal.button.isEnabled()
        )

    def test_19_unavailable_button(self):
        terminal = (
            self.window.command_controller.terminal
        )

        with patch(
            "archon_terminal.terminal_available",
            return_value=False
        ):
            terminal.update_controls()

        self.assertFalse(
            terminal.button.isEnabled()
        )

    def test_20_process_cleanup(self):
        terminal = (
            self.window.command_controller.terminal
        )

        running = MagicMock()
        running.poll.return_value = None

        completed = MagicMock()
        completed.poll.return_value = 0

        terminal.processes = [
            running,
            completed
        ]

        terminal.cleanup()

        self.assertEqual(
            terminal.processes,
            [running]
        )

    def test_21_process_monitor_preserved(self):
        controller = self.window.command_controller

        self.assertIsNotNone(controller.monitor)
        self.assertIsNotNone(controller.process)

    def test_22_version(self):
        self.assertIn(
            "1.1.0",
            self.window.windowTitle()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
