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

from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import (
    QApplication,
    QPushButton,
)

from archon_appearance import (
    DEFAULT_COLOR,
    DEFAULT_ICON,
    DEFAULT_VIEW,
    ICONS,
    COLOR_PRESETS,
    valid_color,
    valid_icon,
    load_appearance,
    save_appearance,
    reset_appearance,
    load_view,
    save_view,
    make_icon,
    appearance_style,
    apply_appearance,
    AppearanceDialog,
)


class AppearanceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = (
            QApplication.instance()
            or QApplication([])
        )

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()

        self.addCleanup(
            self.temp.cleanup
        )

        self.store = QSettings(
            str(
                Path(self.temp.name)
                / "test.ini"
            ),
            QSettings.Format.IniFormat
        )

        self.mock = patch(
            "archon_appearance.settings",
            return_value=self.store
        )

        self.mock.start()
        self.addCleanup(self.mock.stop)

    def test_01_default_color(self):
        self.assertEqual(
            load_appearance(1)["color"],
            DEFAULT_COLOR
        )

    def test_02_default_icon(self):
        self.assertEqual(
            load_appearance(1)["icon"],
            DEFAULT_ICON
        )

    def test_03_valid_color(self):
        self.assertEqual(
            valid_color("#ff0000"),
            "#ff0000"
        )

    def test_04_invalid_color(self):
        self.assertEqual(
            valid_color("invalid"),
            DEFAULT_COLOR
        )

    def test_05_valid_icon(self):
        self.assertEqual(
            valid_icon("Folder"),
            "Folder"
        )

    def test_06_invalid_icon(self):
        self.assertEqual(
            valid_icon("Unknown"),
            DEFAULT_ICON
        )

    def test_07_save_color(self):
        save_appearance(
            1, "#195b3b", "Folder"
        )

        self.assertEqual(
            load_appearance(1)["color"],
            "#195b3b"
        )

    def test_08_save_icon(self):
        save_appearance(
            1, DEFAULT_COLOR, "Disk"
        )

        self.assertEqual(
            load_appearance(1)["icon"],
            "Disk"
        )

    def test_09_independent_commands(self):
        save_appearance(
            1, "#ff0000", "Disk"
        )

        save_appearance(
            2, "#00ff00", "Folder"
        )

        self.assertNotEqual(
            load_appearance(1),
            load_appearance(2)
        )

    def test_10_reset_color(self):
        save_appearance(
            1, "#ff0000", "Disk"
        )

        reset_appearance(1)

        self.assertEqual(
            load_appearance(1)["color"],
            DEFAULT_COLOR
        )

    def test_11_reset_icon(self):
        save_appearance(
            1, "#ff0000", "Disk"
        )

        reset_appearance(1)

        self.assertEqual(
            load_appearance(1)["icon"],
            DEFAULT_ICON
        )

    def test_12_default_view(self):
        self.assertEqual(
            load_view(),
            DEFAULT_VIEW
        )

    def test_13_save_button_view(self):
        save_view(1)

        self.assertEqual(
            load_view(), 1
        )

    def test_14_save_list_view(self):
        save_view(1)
        save_view(0)

        self.assertEqual(
            load_view(), 0
        )

    def test_15_invalid_view(self):
        with self.assertRaises(ValueError):
            save_view(9)

    def test_16_corrupt_view(self):
        self.store.setValue(
            "interface/view",
            "invalid"
        )

        self.assertEqual(
            load_view(),
            DEFAULT_VIEW
        )

    def test_17_no_icon(self):
        self.assertTrue(
            make_icon("None").isNull()
        )

    def test_18_folder_icon(self):
        self.assertFalse(
            make_icon("Folder").isNull()
        )

    def test_19_all_icons(self):
        for name in ICONS:
            make_icon(name)

    def test_20_color_presets(self):
        for color in COLOR_PRESETS.values():
            self.assertEqual(
                valid_color(color),
                color
            )

    def test_21_dark_color_text(self):
        self.assertIn(
            "color: #ffffff",
            appearance_style("#000000")
        )

    def test_22_light_color_text(self):
        self.assertIn(
            "color: #101010",
            appearance_style("#ffffff")
        )

    def test_23_disabled_style(self):
        self.assertIn(
            "QPushButton:disabled",
            appearance_style("#ff0000")
        )

    def test_24_apply_color(self):
        button = QPushButton("Test")

        save_appearance(
            1, "#195b3b", "None"
        )

        apply_appearance(button, 1)

        self.assertIn(
            "#195b3b",
            button.styleSheet()
        )

    def test_25_apply_icon(self):
        button = QPushButton("Test")

        save_appearance(
            1, DEFAULT_COLOR, "Folder"
        )

        apply_appearance(button, 1)

        self.assertFalse(
            button.icon().isNull()
        )

    def test_26_preserve_default_style(self):
        button = QPushButton("Test")

        original = "QPushButton { padding: 12px; }"

        button.setStyleSheet(original)

        apply_appearance(button, 1)

        self.assertEqual(
            button.styleSheet(),
            original
        )

    def test_27_dialog_preview(self):
        dialog = AppearanceDialog(
            None, 1, "List directory"
        )

        self.assertEqual(
            dialog.preview.text(),
            "List directory"
        )

        dialog.close()

    def test_28_dialog_preset(self):
        dialog = AppearanceDialog(
            None, 1, "Test"
        )

        dialog.presets.setCurrentText(
            "Green"
        )

        self.assertEqual(
            dialog.color,
            COLOR_PRESETS["Green"]
        )

        dialog.close()

    def test_29_dialog_save(self):
        dialog = AppearanceDialog(
            None, 1, "Test"
        )

        dialog.presets.setCurrentText(
            "Purple"
        )

        dialog.icons.setCurrentText(
            "Folder"
        )

        dialog.save()

        self.assertEqual(
            load_appearance(1),
            {
                "color": COLOR_PRESETS["Purple"],
                "icon": "Folder",
            }
        )

    def test_30_dialog_cancel(self):
        dialog = AppearanceDialog(
            None, 1, "Test"
        )

        dialog.presets.setCurrentText(
            "Red"
        )

        dialog.reject()

        self.assertEqual(
            load_appearance(1)["color"],
            DEFAULT_COLOR
        )

    def test_31_dialog_reset(self):
        save_appearance(
            1, "#ff0000", "Disk"
        )

        dialog = AppearanceDialog(
            None, 1, "Test"
        )

        dialog.reset_preview()
        dialog.save()

        self.assertEqual(
            load_appearance(1),
            {
                "color": DEFAULT_COLOR,
                "icon": DEFAULT_ICON,
            }
        )

    def test_32_settings_persistence(self):
        save_appearance(
            1, "#195b3b", "Folder"
        )

        save_view(1)

        reopened = QSettings(
            self.store.fileName(),
            QSettings.Format.IniFormat
        )

        self.assertEqual(
            reopened.value(
                "commands/1/color"
            ),
            "#195b3b"
        )

        self.assertEqual(
            int(
                reopened.value(
                    "interface/view"
                )
            ),
            1
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
