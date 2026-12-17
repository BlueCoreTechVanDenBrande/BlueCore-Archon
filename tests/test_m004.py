import os
import sys
import unittest
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtWidgets import QApplication

from archon_database import ArchonDatabase
from archon_commands import validate_command
from archon_variables import (
    extract_variables,
    variable_label,
    resolve_arguments,
    resolved_preview,
    VariableDialog,
)
from BlueCore_Archon import ArchonWindow


class VariableTests(unittest.TestCase):
    def test_01_no_variables(self):
        self.assertEqual(
            extract_variables("df -h"), []
        )

    def test_02_single_variable(self):
        self.assertEqual(
            extract_variables("ls {directory}"),
            ["directory"]
        )

    def test_03_multiple_variables(self):
        self.assertEqual(
            extract_variables(
                "printf {first} {second}"
            ),
            ["first", "second"]
        )

    def test_04_duplicate_variables(self):
        self.assertEqual(
            extract_variables(
                "printf {name} {name}"
            ),
            ["name"]
        )

    def test_05_variable_order(self):
        self.assertEqual(
            extract_variables(
                "printf {z} {a} {b}"
            ),
            ["z", "a", "b"]
        )

    def test_06_variable_label(self):
        self.assertEqual(
            variable_label("file_name"),
            "File name"
        )

    def test_07_resolve_directory(self):
        self.assertEqual(
            resolve_arguments(
                "ls -lah {directory}",
                {"directory": "/home"}
            ),
            ["ls", "-lah", "/home"]
        )

    def test_08_spaces_preserved(self):
        self.assertEqual(
            resolve_arguments(
                "ls {directory}",
                {"directory": "/tmp/My Folder"}
            ),
            ["ls", "/tmp/My Folder"]
        )

    def test_09_quoted_template(self):
        self.assertEqual(
            resolve_arguments(
                'ls "{directory}"',
                {"directory": "/tmp/My Folder"}
            ),
            ["ls", "/tmp/My Folder"]
        )

    def test_10_missing_value(self):
        with self.assertRaises(ValueError):
            resolve_arguments(
                "ls {directory}", {}
            )

    def test_11_empty_value(self):
        with self.assertRaises(ValueError):
            resolve_arguments(
                "ls {directory}",
                {"directory": ""}
            )

    def test_12_whitespace_value(self):
        with self.assertRaises(ValueError):
            resolve_arguments(
                "ls {directory}",
                {"directory": "   "}
            )

    def test_13_repeated_value(self):
        self.assertEqual(
            resolve_arguments(
                "printf {name} {name}",
                {"name": "Archon"}
            ),
            ["printf", "Archon", "Archon"]
        )

    def test_14_quotes_preserved(self):
        self.assertEqual(
            resolve_arguments(
                "printf {text}",
                {"text": 'Hello "Archon"'}
            ),
            ["printf", 'Hello "Archon"']
        )

    def test_15_no_recursive_expansion(self):
        self.assertEqual(
            resolve_arguments(
                "printf {text}",
                {"text": "{another}"}
            ),
            ["printf", "{another}"]
        )

    def test_16_normal_command(self):
        self.assertEqual(
            resolve_arguments("df -h", {}),
            ["df", "-h"]
        )

    def test_17_executable_variable_rejected(self):
        with self.assertRaises(ValueError):
            resolve_arguments(
                "{program} -h",
                {"program": "df"}
            )

    def test_18_preview(self):
        self.assertEqual(
            resolved_preview(
                "ls {directory}",
                {"directory": "/tmp/My Folder"}
            ),
            "ls '/tmp/My Folder'"
        )

    def test_19_null_character_rejected(self):
        with self.assertRaises(ValueError):
            resolve_arguments(
                "printf {text}",
                {"text": "Hello\x00World"}
            )

    def test_20_variable_limit(self):
        command = "printf " + " ".join(
            "{v" + str(i) + "}"
            for i in range(31)
        )

        with self.assertRaises(ValueError):
            extract_variables(command)

    def test_21_template_validation(self):
        result = validate_command(
            "Directory",
            'ls -lah "{directory}"',
            ""
        )

        self.assertEqual(
            result[1],
            'ls -lah "{directory}"'
        )


class InterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_22_dialog_fields(self):
        dialog = VariableDialog(
            None, "printf {first} {second}"
        )

        self.assertEqual(
            list(dialog.fields),
            ["first", "second"]
        )

        dialog.close()

    def test_23_dialog_preview(self):
        dialog = VariableDialog(
            None, "ls {directory}"
        )

        dialog.fields["directory"].setText("/home")

        self.assertEqual(
            dialog.preview.toPlainText(),
            "ls /home"
        )

        self.assertTrue(
            dialog.execute_button.isEnabled()
        )

        dialog.close()

    def test_24_empty_dialog_disabled(self):
        dialog = VariableDialog(
            None, "ls {directory}"
        )

        self.assertFalse(
            dialog.execute_button.isEnabled()
        )

        dialog.close()

    def test_25_template_persistence(self):
        db = ArchonDatabase(":memory:")

        try:
            profile = db.create_profile("System")

            cid = db.create_command(
                profile,
                "List directory",
                "ls -lah {directory}"
            )

            self.assertEqual(
                db.get_command(cid)["command"],
                "ls -lah {directory}"
            )
        finally:
            db.close()

    def test_26_version(self):
        db = ArchonDatabase(":memory:")
        window = ArchonWindow(db)

        self.assertIn(
            "1.1.0",
            window.windowTitle()
        )

        window.close()

    def test_27_dialog_values(self):
        dialog = VariableDialog(
            None, "printf {text}"
        )

        dialog.fields["text"].setText("BlueCore Archon")
        dialog.validate()

        self.assertEqual(
            dialog.values,
            {"text": "BlueCore Archon"}
        )

        dialog.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
