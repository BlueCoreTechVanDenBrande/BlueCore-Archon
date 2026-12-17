import os
import sys
import shlex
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
from BlueCore_Archon import ArchonWindow

from archon_terminal import (
    terminal_arguments,
    command_terminal_arguments,
    open_terminal,
)

from archon_variables import resolve_arguments


class TerminalCommandTests(unittest.TestCase):

    def setUp(self):
        self.lookup = patch(
            "archon_terminal.shutil.which",
            return_value="/usr/bin/qterminal"
        )

        self.lookup.start()
        self.addCleanup(self.lookup.stop)

    def test_01_command_arguments(self):
        args = command_terminal_arguments(
            "/tmp", ["df", "-h"]
        )

        self.assertEqual(
            args,
            [
                "/usr/bin/qterminal",
                "--workdir",
                "/tmp",
                "--execute",
                "df -h"
            ]
        )

    def test_02_open_terminal_preserved(self):
        self.assertEqual(
            terminal_arguments("/tmp"),
            [
                "/usr/bin/qterminal",
                "--workdir",
                "/tmp"
            ]
        )

    def test_03_empty_command(self):
        with self.assertRaises(ValueError):
            command_terminal_arguments(
                "/tmp", []
            )

    def test_04_null_character(self):
        with self.assertRaises(ValueError):
            command_terminal_arguments(
                "/tmp",
                ["echo", "hello\x00world"]
            )

    def test_05_invalid_argument(self):
        with self.assertRaises(ValueError):
            command_terminal_arguments(
                "/tmp", ["echo", 123]
            )

    def test_06_working_directory_spaces(self):
        with tempfile.TemporaryDirectory(
            prefix="Archon Test "
        ) as directory:

            args = command_terminal_arguments(
                directory, ["pwd"]
            )

            self.assertEqual(args[2], directory)

    def test_07_argument_spaces(self):
        original = [
            "echo",
            "BlueCore Archon"
        ]

        args = command_terminal_arguments(
            "/tmp", original
        )

        self.assertEqual(
            shlex.split(args[-1]),
            original
        )

    def test_08_argument_quotes(self):
        original = [
            "echo",
            'Hello "Archon"'
        ]

        args = command_terminal_arguments(
            "/tmp", original
        )

        self.assertEqual(
            shlex.split(args[-1]),
            original
        )

    def test_09_variable_command(self):
        original = resolve_arguments(
            'ls -lah "{directory}"',
            {"directory": "/tmp/My Folder"}
        )

        args = command_terminal_arguments(
            "/tmp", original
        )

        self.assertEqual(
            shlex.split(args[-1]),
            ["ls", "-lah", "/tmp/My Folder"]
        )

    def test_10_launch_command(self):
        with patch(
            "archon_terminal.subprocess.Popen"
        ) as launch:

            open_terminal(
                "/tmp", ["pwd"]
            )

            launch.assert_called_once()

            self.assertEqual(
                launch.call_args.args[0],
                [
                    "/usr/bin/qterminal",
                    "--workdir",
                    "/tmp",
                    "--execute",
                    "pwd"
                ]
            )

    def test_11_launch_directory(self):
        with patch(
            "archon_terminal.subprocess.Popen"
        ) as launch:

            open_terminal(
                "/tmp", ["pwd"]
            )

            self.assertEqual(
                launch.call_args.kwargs["cwd"],
                "/tmp"
            )

    def test_12_launch_session(self):
        with patch(
            "archon_terminal.subprocess.Popen"
        ) as launch:

            open_terminal(
                "/tmp", ["pwd"]
            )

            self.assertTrue(
                launch.call_args.kwargs[
                    "start_new_session"
                ]
            )

    def test_13_missing_terminal(self):
        with patch(
            "archon_terminal.shutil.which",
            return_value=None
        ):
            with self.assertRaises(RuntimeError):
                command_terminal_arguments(
                    "/tmp", ["pwd"]
                )


class TerminalButtonTests(unittest.TestCase):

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

        self.terminal = self.controller.terminal

    def tearDown(self):
        self.window.close()

    def test_14_open_button_preserved(self):
        self.assertEqual(
            self.terminal.button.text(),
            "Open Terminal"
        )

    def test_15_run_button_created(self):
        self.assertEqual(
            self.terminal.run_button.text(),
            "Run in Terminal"
        )

    def test_16_no_selection_disabled(self):
        with patch(
            "archon_terminal.terminal_available",
            return_value=True
        ):
            with patch.object(
                self.controller,
                "selected_command",
                return_value=None
            ):
                self.terminal.update_controls()

        self.assertFalse(
            self.terminal.run_button.isEnabled()
        )

    def test_17_selection_enabled(self):
        with patch(
            "archon_terminal.terminal_available",
            return_value=True
        ):
            with patch.object(
                self.controller,
                "selected_command",
                return_value={
                    "name": "Test",
                    "command": "pwd"
                }
            ):
                self.terminal.update_controls()

        self.assertTrue(
            self.terminal.run_button.isEnabled()
        )

    def test_18_missing_terminal_disabled(self):
        with patch(
            "archon_terminal.terminal_available",
            return_value=False
        ):
            self.terminal.update_controls()

        self.assertFalse(
            self.terminal.run_button.isEnabled()
        )

    def test_19_monitor_preserved(self):
        self.assertIsNotNone(
            self.controller.monitor
        )

    def test_20_version(self):
        self.assertIn(
            "1.1.0",
            self.window.windowTitle()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
