import os
import sys
import unittest
import subprocess
import xml.etree.ElementTree as ET

from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon

from archon_database import ArchonDatabase

from archon_desktop import (
    APP_DIRECTORY,
    ICON_FILE,
    APPLICATION_NAME,
    DESKTOP_ID,
    SLOGAN,
    application_icon,
    configure_application,
    AboutDialog,
)

from BlueCore_Archon import (
    ArchonWindow,
    VERSION,
    MILESTONE,
)


class DesktopAssetTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = (
            QApplication.instance()
            or QApplication([])
        )

    def test_01_icon_exists(self):
        self.assertTrue(
            ICON_FILE.is_file()
        )

    def test_02_icon_extension(self):
        self.assertEqual(
            ICON_FILE.suffix,
            ".svg"
        )

    def test_03_valid_svg(self):
        root = ET.parse(ICON_FILE).getroot()

        self.assertTrue(
            root.tag.endswith("svg")
        )

    def test_04_svg_dimensions(self):
        root = ET.parse(ICON_FILE).getroot()

        self.assertEqual(
            root.attrib["width"],
            "512"
        )

        self.assertEqual(
            root.attrib["height"],
            "512"
        )

    def test_05_svg_viewbox(self):
        root = ET.parse(ICON_FILE).getroot()

        self.assertEqual(
            root.attrib["viewBox"],
            "0 0 512 512"
        )

    def test_06_icon_loads(self):
        self.assertFalse(
            application_icon().isNull()
        )

    def test_07_icon_small(self):
        pixmap = application_icon().pixmap(
            16, 16
        )

        self.assertFalse(pixmap.isNull())

    def test_08_icon_medium(self):
        pixmap = application_icon().pixmap(
            48, 48
        )

        self.assertFalse(pixmap.isNull())

    def test_09_icon_large(self):
        pixmap = application_icon().pixmap(
            256, 256
        )

        self.assertFalse(pixmap.isNull())

    def test_10_icon_absolute_path(self):
        self.assertTrue(
            ICON_FILE.is_absolute()
        )

    def test_11_application_name(self):
        configure_application()

        self.assertEqual(
            self.app.applicationName(),
            APPLICATION_NAME
        )

    def test_12_display_name(self):
        configure_application()

        self.assertEqual(
            self.app.applicationDisplayName(),
            APPLICATION_NAME
        )

    def test_13_desktop_identity(self):
        configure_application()

        self.assertEqual(
            self.app.desktopFileName(),
            DESKTOP_ID
        )

    def test_14_application_icon(self):
        configure_application()

        self.assertFalse(
            self.app.windowIcon().isNull()
        )

    def test_15_launcher_exists(self):
        self.assertTrue(
            (
                APP_DIRECTORY / "launch_archon.sh"
            ).is_file()
        )

    def test_16_launcher_executable(self):
        self.assertTrue(
            os.access(
                APP_DIRECTORY / "launch_archon.sh",
                os.X_OK
            )
        )

    def test_17_launcher_syntax(self):
        result = subprocess.run(
            [
                "bash",
                "-n",
                str(
                    APP_DIRECTORY / "launch_archon.sh"
                ),
            ],
            capture_output=True,
            timeout=10
        )

        self.assertEqual(
            result.returncode,
            0
        )

    def test_18_launcher_location_independent(self):
        source = (
            APP_DIRECTORY / "launch_archon.sh"
        ).read_text()

        self.assertIn(
            "BASH_SOURCE[0]",
            source
        )

        self.assertIn(
            'cd "$APP_DIR"',
            source
        )

    def test_19_launcher_uses_exec(self):
        source = (
            APP_DIRECTORY / "launch_archon.sh"
        ).read_text()

        self.assertIn(
            "exec python3",
            source
        )

    def test_20_slogan_preserved(self):
        self.assertEqual(
            SLOGAN,
            "DEFINE. CONTROL. EXECUTE."
        )


class DesktopInterfaceTests(unittest.TestCase):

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

        self.command = self.db.create_command(
            self.profile,
            "Disk usage",
            "df -h",
            "Display disk space",
            "/tmp"
        )

        self.window = ArchonWindow(self.db)

        self.controller = (
            self.window.desktop_controller
        )

    def tearDown(self):
        self.window.close()
        self.app.processEvents()

    def test_21_window_icon(self):
        self.assertFalse(
            self.window.windowIcon().isNull()
        )

    def test_22_about_button(self):
        self.assertEqual(
            self.controller.button.text(),
            "About"
        )

    def test_23_about_button_icon(self):
        self.assertFalse(
            self.controller.button.icon().isNull()
        )

    def test_24_about_dialog_title(self):
        dialog = AboutDialog(
            self.window,
            VERSION,
            MILESTONE
        )

        self.assertEqual(
            dialog.windowTitle(),
            "About BlueCore Archon"
        )

        dialog.close()

    def test_25_about_dialog_icon(self):
        dialog = AboutDialog(
            self.window,
            VERSION,
            MILESTONE
        )

        self.assertFalse(
            dialog.windowIcon().isNull()
        )

        dialog.close()

    def test_26_about_opens(self):
        with patch(
            "archon_desktop.AboutDialog.exec"
        ) as execute:

            self.controller.show_about()

            execute.assert_called_once()

    def test_27_about_does_not_execute_command(self):
        with patch.object(
            self.window.command_controller,
            "run_command"
        ) as run:

            with patch(
                "archon_desktop.AboutDialog.exec"
            ):
                self.controller.show_about()

            run.assert_not_called()

    def test_28_profiles_preserved(self):
        self.assertEqual(
            len(self.db.profiles()),
            1
        )

    def test_29_commands_preserved(self):
        self.assertEqual(
            len(
                self.db.commands(self.profile)
            ),
            1
        )

    def test_30_favorites_preserved(self):
        self.assertIsNotNone(
            self.window.favorites
        )

    def test_31_search_preserved(self):
        self.assertIsNotNone(
            self.window.command_search
        )

    def test_32_export_preserved(self):
        self.assertIsNotNone(
            self.window.export_controller
        )

    def test_33_import_preserved(self):
        self.assertIsNotNone(
            self.window.import_controller
        )

    def test_34_history_preserved(self):
        self.assertIsNotNone(
            self.window.command_controller.history
        )

    def test_35_terminal_preserved(self):
        self.assertIsNotNone(
            self.window.command_controller.terminal
        )

    def test_36_button_view_preserved(self):
        self.assertIsNotNone(
            self.window.command_button_view
        )

    def test_37_version(self):
        self.assertEqual(
            VERSION,
            "1.1.0"
        )

    def test_38_milestone(self):
        self.assertEqual(
            MILESTONE,
            "M008-A"
        )

    def test_39_window_title(self):
        self.assertIn(
            VERSION,
            self.window.windowTitle()
        )

    def test_40_about_version(self):
        self.assertEqual(
            self.controller.version,
            VERSION
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
