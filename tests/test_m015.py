import os
import sys
import json
import tempfile
import unittest

from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QKeySequence

from archon_shortcuts import (
    DEFAULT_SHORTCUTS,
    ACTION_LABELS,
    SETTINGS_KEY,
    normalize_shortcut,
    validate_shortcuts,
    ShortcutSettings,
    ShortcutDialog,
)


class ShortcutValidationTests(unittest.TestCase):

    def test_defaults_valid(self):
        self.assertEqual(
            validate_shortcuts(DEFAULT_SHORTCUTS),
            DEFAULT_SHORTCUTS
        )

    def test_default_count(self):
        self.assertEqual(len(DEFAULT_SHORTCUTS), 7)

    def test_labels_complete(self):
        self.assertEqual(
            set(ACTION_LABELS),
            set(DEFAULT_SHORTCUTS)
        )

    def test_normalization(self):
        self.assertEqual(
            normalize_shortcut("ctrl+shift+f"),
            "Ctrl+Shift+F"
        )

    def test_empty_shortcut(self):
        self.assertEqual(normalize_shortcut(""), "")

    def test_whitespace(self):
        self.assertEqual(
            normalize_shortcut("   "),
            ""
        )

    def test_invalid_type(self):
        with self.assertRaises(ValueError):
            normalize_shortcut(123)

    def test_invalid_key(self):
        with self.assertRaises(ValueError):
            normalize_shortcut("NotARealKey")

    def test_plain_letter_rejected(self):
        with self.assertRaises(ValueError):
            normalize_shortcut("A")

    def test_shift_only_rejected(self):
        with self.assertRaises(ValueError):
            normalize_shortcut("Shift+A")

    def test_reserved_copy(self):
        with self.assertRaises(ValueError):
            normalize_shortcut("Ctrl+C")

    def test_reserved_paste(self):
        with self.assertRaises(ValueError):
            normalize_shortcut("Ctrl+V")

    def test_reserved_close(self):
        with self.assertRaises(ValueError):
            normalize_shortcut("Alt+F4")

    def test_multiple_sequences_rejected(self):
        with self.assertRaises(ValueError):
            normalize_shortcut("Ctrl+K, Ctrl+P")

    def test_duplicate_rejected(self):
        values = dict(DEFAULT_SHORTCUTS)

        values["quick_command"] = (
            values["profile_search"]
        )

        with self.assertRaises(ValueError):
            validate_shortcuts(values)

    def test_multiple_disabled_allowed(self):
        values = {
            action: ""
            for action in DEFAULT_SHORTCUTS
        }

        self.assertEqual(
            validate_shortcuts(values),
            values
        )

    def test_missing_action(self):
        values = dict(DEFAULT_SHORTCUTS)
        del values["quick_command"]

        with self.assertRaises(ValueError):
            validate_shortcuts(values)

    def test_unknown_action(self):
        values = dict(DEFAULT_SHORTCUTS)
        values["unknown"] = "Ctrl+Alt+U"

        with self.assertRaises(ValueError):
            validate_shortcuts(values)

    def test_invalid_configuration(self):
        with self.assertRaises(ValueError):
            validate_shortcuts([])

    def test_custom_shortcut(self):
        self.assertEqual(
            normalize_shortcut("Ctrl+Alt+F"),
            "Ctrl+Alt+F"
        )


class ShortcutSettingsTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()

        self.path = str(
            Path(self.temp.name) / "settings.ini"
        )

        self.store = QSettings(
            self.path,
            QSettings.Format.IniFormat
        )

        self.settings = ShortcutSettings(self.store)

    def tearDown(self):
        self.store.sync()
        self.temp.cleanup()

    def test_load_defaults(self):
        self.assertEqual(
            self.settings.load(),
            DEFAULT_SHORTCUTS
        )

    def test_save_custom(self):
        values = dict(DEFAULT_SHORTCUTS)
        values["quick_command"] = "Ctrl+Alt+L"

        self.settings.save(values)

        self.assertEqual(
            self.settings.load(),
            values
        )

    def test_persistence(self):
        values = dict(DEFAULT_SHORTCUTS)
        values["quick_command"] = "Ctrl+Alt+L"

        self.settings.save(values)

        second_store = QSettings(
            self.path,
            QSettings.Format.IniFormat
        )

        second = ShortcutSettings(second_store)

        self.assertEqual(second.load(), values)

    def test_disabled_persistence(self):
        values = dict(DEFAULT_SHORTCUTS)
        values["copy_output"] = ""

        self.settings.save(values)

        self.assertEqual(
            self.settings.load()["copy_output"],
            ""
        )

    def test_corrupted_json(self):
        self.store.setValue(SETTINGS_KEY, "{invalid")

        self.assertEqual(
            self.settings.load(),
            DEFAULT_SHORTCUTS
        )

    def test_invalid_json_type(self):
        self.store.setValue(SETTINGS_KEY, "[]")

        self.assertEqual(
            self.settings.load(),
            DEFAULT_SHORTCUTS
        )

    def test_partial_configuration(self):
        self.store.setValue(
            SETTINGS_KEY,
            json.dumps({
                "quick_command": "Ctrl+Alt+L"
            })
        )

        values = self.settings.load()

        self.assertEqual(
            values["quick_command"],
            "Ctrl+Alt+L"
        )

        self.assertEqual(
            values["save_output"],
            DEFAULT_SHORTCUTS["save_output"]
        )

    def test_other_settings_preserved(self):
        self.store.setValue(
            "interface/view",
            1
        )

        self.settings.save(DEFAULT_SHORTCUTS)

        self.assertEqual(
            int(self.store.value("interface/view")),
            1
        )

    def test_invalid_save_preserves_previous(self):
        self.settings.save(DEFAULT_SHORTCUTS)

        values = dict(DEFAULT_SHORTCUTS)
        values["quick_command"] = "Ctrl+C"

        with self.assertRaises(ValueError):
            self.settings.save(values)

        self.assertEqual(
            self.settings.load(),
            DEFAULT_SHORTCUTS
        )

    def test_defaults_not_mutated(self):
        values = self.settings.load()
        values["quick_command"] = ""

        self.assertEqual(
            DEFAULT_SHORTCUTS["quick_command"],
            "Ctrl+L"
        )


class FakeController:

    def __init__(self):
        self.values = dict(DEFAULT_SHORTCUTS)

    def apply(self, values):
        self.values = validate_shortcuts(values)


class ShortcutDialogTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = (
            QApplication.instance()
            or QApplication([])
        )

    def setUp(self):
        self.controller = FakeController()

        self.dialog = ShortcutDialog(
            None,
            self.controller
        )

    def tearDown(self):
        self.dialog.reject()
        self.dialog.deleteLater()
        self.app.processEvents()

    def test_editors_created(self):
        self.assertEqual(
            len(self.dialog.editors),
            len(DEFAULT_SHORTCUTS)
        )

    def test_default_values(self):
        self.assertEqual(
            self.dialog.values(),
            DEFAULT_SHORTCUTS
        )

    def test_edit_shortcut(self):
        self.dialog.editors[
            "quick_command"
        ].setKeySequence(
            QKeySequence("Ctrl+Alt+L")
        )

        self.assertEqual(
            self.dialog.values()["quick_command"],
            "Ctrl+Alt+L"
        )

    def test_clear_shortcut(self):
        self.dialog.editors[
            "quick_command"
        ].clear()

        self.assertEqual(
            self.dialog.values()["quick_command"],
            ""
        )

    def test_restore_defaults(self):
        self.dialog.editors[
            "quick_command"
        ].clear()

        self.dialog.restore_defaults()

        self.assertEqual(
            self.dialog.values(),
            DEFAULT_SHORTCUTS
        )

    def test_save_changes(self):
        self.dialog.editors[
            "quick_command"
        ].setKeySequence(
            QKeySequence("Ctrl+Alt+L")
        )

        self.dialog.save()

        self.assertEqual(
            self.controller.values["quick_command"],
            "Ctrl+Alt+L"
        )

    def test_conflict_rejected(self):
        self.dialog.editors[
            "quick_command"
        ].setKeySequence(
            QKeySequence(
                DEFAULT_SHORTCUTS["profile_search"]
            )
        )

        self.dialog.save()

        self.assertTrue(
            self.dialog.status.text()
        )

        self.assertEqual(
            self.controller.values,
            DEFAULT_SHORTCUTS
        )

    def test_cancel_preserves_values(self):
        self.dialog.editors[
            "quick_command"
        ].clear()

        self.dialog.reject()

        self.assertEqual(
            self.controller.values,
            DEFAULT_SHORTCUTS
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
