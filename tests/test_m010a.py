import os
import sys
import tempfile
import unittest

from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtWidgets import QApplication

from archon_variable_types import (
    VARIABLE_TYPES,
    validate_typed_value,
    parse_options,
)

from archon_variables import (
    VariableDialog,
    resolve_arguments,
)


class TypedValueTests(unittest.TestCase):

    def test_text_preserved(self):
        self.assertEqual(
            validate_typed_value(
                "Text", "Hello Archon"
            ),
            "Hello Archon"
        )

    def test_empty_text_rejected(self):
        with self.assertRaises(ValueError):
            validate_typed_value("Text", "")

    def test_whitespace_rejected(self):
        with self.assertRaises(ValueError):
            validate_typed_value("Text", "   ")

    def test_integer(self):
        self.assertEqual(
            validate_typed_value("Integer", "42"),
            "42"
        )

    def test_negative_integer(self):
        self.assertEqual(
            validate_typed_value("Integer", "-42"),
            "-42"
        )

    def test_integer_rejects_decimal(self):
        with self.assertRaises(ValueError):
            validate_typed_value("Integer", "2.5")

    def test_integer_rejects_text(self):
        with self.assertRaises(ValueError):
            validate_typed_value("Integer", "abc")

    def test_decimal(self):
        self.assertEqual(
            validate_typed_value("Decimal", "2.50"),
            "2.50"
        )

    def test_negative_decimal(self):
        self.assertEqual(
            validate_typed_value("Decimal", "-2.5"),
            "-2.5"
        )

    def test_decimal_rejects_nan(self):
        with self.assertRaises(ValueError):
            validate_typed_value("Decimal", "NaN")

    def test_decimal_rejects_infinity(self):
        with self.assertRaises(ValueError):
            validate_typed_value("Decimal", "Infinity")

    def test_existing_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "Test File.txt"
            path.write_text("Archon")

            self.assertEqual(
                validate_typed_value("File", str(path)),
                str(path)
            )

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                validate_typed_value(
                    "File", str(Path(temp) / "missing")
                )

    def test_existing_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(
                validate_typed_value("Folder", temp),
                temp
            )

    def test_folder_rejects_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.txt"
            path.write_text("Archon")

            with self.assertRaises(ValueError):
                validate_typed_value(
                    "Folder", str(path)
                )

    def test_file_rejects_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                validate_typed_value("File", temp)

    def test_dropdown(self):
        self.assertEqual(
            validate_typed_value(
                "Dropdown", "Blue", ["Red", "Blue"]
            ),
            "Blue"
        )

    def test_dropdown_invalid_option(self):
        with self.assertRaises(ValueError):
            validate_typed_value(
                "Dropdown", "Green", ["Red", "Blue"]
            )

    def test_boolean_true(self):
        self.assertEqual(
            validate_typed_value("Boolean", "true"),
            "true"
        )

    def test_boolean_false(self):
        self.assertEqual(
            validate_typed_value("Boolean", "false"),
            "false"
        )

    def test_boolean_invalid(self):
        with self.assertRaises(ValueError):
            validate_typed_value("Boolean", "maybe")

    def test_option_parsing(self):
        self.assertEqual(
            parse_options("Red\nBlue\nGreen"),
            ["Red", "Blue", "Green"]
        )

    def test_duplicate_options(self):
        self.assertEqual(
            parse_options("Red\nBlue\nRed"),
            ["Red", "Blue"]
        )

    def test_empty_options(self):
        with self.assertRaises(ValueError):
            parse_options(" \n ")

    def test_option_limit(self):
        with self.assertRaises(ValueError):
            parse_options(
                "\n".join(str(i) for i in range(101))
            )

    def test_unknown_type(self):
        with self.assertRaises(ValueError):
            validate_typed_value("Unknown", "test")

    def test_null_rejected(self):
        with self.assertRaises(ValueError):
            validate_typed_value("Text", "a\x00b")

    def test_value_length_limit(self):
        with self.assertRaises(ValueError):
            validate_typed_value("Text", "x" * 8193)


class TypedDialogTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.dialog = VariableDialog(
            None, "printf {value}"
        )

        self.field = self.dialog.typed_fields["value"]

    def tearDown(self):
        self.dialog.close()

    def test_default_type(self):
        self.assertEqual(
            self.field.current_type(), "Text"
        )

    def test_all_types_available(self):
        self.assertEqual(
            self.field.kind.count(),
            len(VARIABLE_TYPES)
        )

    def test_existing_text_field_compatible(self):
        self.dialog.fields["value"].setText("Archon")

        self.assertEqual(
            self.dialog.current_values(),
            {"value": "Archon"}
        )

    def test_integer_preview(self):
        self.field.set_type("Integer")
        self.field.field.setText("25")

        self.assertEqual(
            self.dialog.preview.toPlainText(),
            "printf 25"
        )

    def test_invalid_integer_disables_continue(self):
        self.field.set_type("Integer")
        self.field.field.setText("abc")

        self.assertFalse(
            self.dialog.execute_button.isEnabled()
        )

    def test_decimal_preview(self):
        self.field.set_type("Decimal")
        self.field.field.setText("2.5")

        self.assertEqual(
            self.dialog.preview.toPlainText(),
            "printf 2.5"
        )

    def test_dropdown_without_options(self):
        self.field.set_type("Dropdown")

        self.assertFalse(
            self.dialog.execute_button.isEnabled()
        )

    def test_dropdown_preview(self):
        self.field.set_options(["Red", "Blue"])
        self.field.set_type("Dropdown")
        self.field.dropdown.setCurrentText("Blue")

        self.assertEqual(
            self.dialog.preview.toPlainText(),
            "printf Blue"
        )

    def test_boolean_false_preview(self):
        self.field.set_type("Boolean")

        self.assertEqual(
            self.dialog.preview.toPlainText(),
            "printf false"
        )

    def test_boolean_true_preview(self):
        self.field.set_type("Boolean")
        self.field.checkbox.setChecked(True)

        self.assertEqual(
            self.dialog.preview.toPlainText(),
            "printf true"
        )

    def test_switch_back_to_text(self):
        self.field.field.setText("Archon")
        self.field.set_type("Boolean")
        self.field.set_type("Text")

        self.assertEqual(
            self.dialog.current_values()["value"],
            "Archon"
        )

    def test_folder_input(self):
        with tempfile.TemporaryDirectory() as temp:
            self.field.set_type("Folder")
            self.field.field.setText(temp)

            self.assertTrue(
                self.dialog.execute_button.isEnabled()
            )

    def test_missing_file_disables_continue(self):
        with tempfile.TemporaryDirectory() as temp:
            self.field.set_type("File")
            self.field.field.setText(
                str(Path(temp) / "missing")
            )

            self.assertFalse(
                self.dialog.execute_button.isEnabled()
            )

    def test_spaces_remain_single_argument(self):
        self.field.set_options(["My Folder"])
        self.field.set_type("Dropdown")

        arguments = resolve_arguments(
            self.dialog.command,
            self.dialog.current_values()
        )

        self.assertEqual(
            arguments,
            ["printf", "My Folder"]
        )

    def test_validate_typed_value(self):
        self.field.set_type("Integer")
        self.field.field.setText("42")
        self.dialog.validate()

        self.assertEqual(
            self.dialog.values,
            {"value": "42"}
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
