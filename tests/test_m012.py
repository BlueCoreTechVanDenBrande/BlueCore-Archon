import os
import sys
import tempfile
import unittest

from datetime import datetime
from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtWidgets import QApplication

from BlueCore_Archon import ArchonWindow
from archon_database import ArchonDatabase

from archon_output_export import (
    TEXT_FILTER,
    HTML_FILTER,
    default_filename,
    normalize_destination,
    render_html,
    atomic_write,
    export_output,
)


class OutputExportTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_timestamped_filename(self):
        result = default_filename(
            "txt",
            datetime(2026, 12, 16, 22, 30, 45)
        )

        self.assertEqual(
            result,
            "BlueCore_Archon_Output_"
            "2026-12-16_223045.txt"
        )

    def test_html_filename(self):
        self.assertTrue(
            default_filename("html").endswith(".html")
        )

    def test_text_extension_added(self):
        self.assertEqual(
            normalize_destination(
                "output", TEXT_FILTER
            ),
            Path("output.txt")
        )

    def test_html_extension_added(self):
        self.assertEqual(
            normalize_destination(
                "output", HTML_FILTER
            ),
            Path("output.html")
        )

    def test_existing_extension_preserved(self):
        self.assertEqual(
            normalize_destination(
                "output.html", TEXT_FILTER
            ),
            Path("output.html")
        )

    def test_text_export(self):
        path = self.root / "output.txt"

        export_output(path, "Hello Archon")

        self.assertEqual(
            path.read_text(encoding="utf-8"),
            "Hello Archon"
        )

    def test_unicode_preserved(self):
        path = self.root / "unicode.txt"

        text = "BlueCore café € ✓"

        export_output(path, text)

        self.assertEqual(
            path.read_text(encoding="utf-8"),
            text
        )

    def test_whitespace_preserved(self):
        path = self.root / "output.txt"

        text = "  one\n\ttwo\n\nthree  "

        export_output(path, text)

        self.assertEqual(
            path.read_text(encoding="utf-8"),
            text
        )

    def test_html_export(self):
        path = self.root / "output.html"

        export_output(path, "Hello Archon")

        self.assertIn(
            "<pre>Hello Archon</pre>",
            path.read_text(encoding="utf-8")
        )

    def test_html_escaping(self):
        result = render_html(
            "<script>alert(1)</script>"
        )

        self.assertNotIn("<script>", result)

        self.assertIn(
            "&lt;script&gt;", result
        )

    def test_html_ampersand(self):
        self.assertIn(
            "A &amp; B",
            render_html("A & B")
        )

    def test_html_branding(self):
        result = render_html("Output")

        self.assertIn("BLUECORE ARCHON", result)
        self.assertIn("BlueCore Tech", result)

    def test_html_timestamp(self):
        result = render_html(
            "Output",
            datetime(2026, 12, 16, 22, 30)
        )

        self.assertIn(
            "2026-12-16 22:30:00",
            result
        )

    def test_empty_output_rejected(self):
        with self.assertRaises(ValueError):
            export_output(
                self.root / "output.txt", ""
            )

    def test_whitespace_only_rejected(self):
        with self.assertRaises(ValueError):
            export_output(
                self.root / "output.txt", " \n "
            )

    def test_invalid_format_rejected(self):
        with self.assertRaises(ValueError):
            export_output(
                self.root / "output.exe",
                "Output"
            )

    def test_missing_directory(self):
        with self.assertRaises(OSError):
            export_output(
                self.root / "missing" / "output.txt",
                "Output"
            )

    def test_atomic_replacement(self):
        path = self.root / "output.txt"

        atomic_write(path, "First")
        atomic_write(path, "Second")

        self.assertEqual(
            path.read_text(encoding="utf-8"),
            "Second"
        )

    def test_no_temporary_files_remaining(self):
        atomic_write(
            self.root / "output.txt",
            "Output"
        )

        self.assertEqual(
            len(list(self.root.iterdir())), 1
        )

    def test_failed_replace_preserves_original(self):
        path = self.root / "output.txt"
        path.write_text("Original")

        with patch(
            "archon_output_export.os.replace",
            side_effect=OSError("Test failure")
        ):
            with self.assertRaises(OSError):
                atomic_write(path, "Replacement")

        self.assertEqual(
            path.read_text(),
            "Original"
        )

        self.assertEqual(
            len(list(self.root.iterdir())), 1
        )


class OutputInterfaceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()

        self.db = ArchonDatabase(":memory:")
        self.window = ArchonWindow(self.db)
        self.controller = self.window.output_export

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()
        self.temp.cleanup()

    def test_button_exists(self):
        self.assertEqual(
            self.controller.button.text(),
            "Save output"
        )

    def test_empty_output_disables_button(self):
        self.window.output.clear()

        self.assertFalse(
            self.controller.button.isEnabled()
        )

    def test_output_enables_button(self):
        self.window.output.setPlainText("Output")

        self.assertTrue(
            self.controller.button.isEnabled()
        )

    def test_cancel_preserves_output(self):
        self.window.output.setPlainText("Original")

        with patch(
            "archon_output_export."
            "QFileDialog.getSaveFileName",
            return_value=("", TEXT_FILTER)
        ):
            self.controller.save_output()

        self.assertEqual(
            self.window.output.toPlainText(),
            "Original"
        )

    def test_save_text(self):
        path = Path(self.temp.name) / "output.txt"

        self.window.output.setPlainText("Original")

        with patch(
            "archon_output_export."
            "QFileDialog.getSaveFileName",
            return_value=(str(path), TEXT_FILTER)
        ), patch(
            "archon_output_export."
            "QMessageBox.information"
        ):
            self.controller.save_output()

        self.assertEqual(
            path.read_text(),
            "Original"
        )

        self.assertEqual(
            self.window.output.toPlainText(),
            "Original"
        )

    def test_save_html(self):
        path = Path(self.temp.name) / "output.html"

        self.window.output.setPlainText("Report")

        with patch(
            "archon_output_export."
            "QFileDialog.getSaveFileName",
            return_value=(str(path), HTML_FILTER)
        ), patch(
            "archon_output_export."
            "QMessageBox.information"
        ):
            self.controller.save_output()

        self.assertIn(
            "<pre>Report</pre>",
            path.read_text()
        )

    def test_save_remembers_directory(self):
        path = Path(self.temp.name) / "output.txt"

        self.window.output.setPlainText("Output")

        with patch(
            "archon_output_export."
            "QFileDialog.getSaveFileName",
            return_value=(str(path), TEXT_FILTER)
        ), patch(
            "archon_output_export."
            "QMessageBox.information"
        ):
            self.controller.save_output()

        self.assertEqual(
            self.controller.last_directory,
            path.parent
        )

    def test_export_failure_reported(self):
        path = (
            Path(self.temp.name) /
            "missing" /
            "output.txt"
        )

        self.window.output.setPlainText("Output")

        with patch(
            "archon_output_export."
            "QFileDialog.getSaveFileName",
            return_value=(str(path), TEXT_FILTER)
        ), patch(
            "archon_output_export."
            "QMessageBox.warning"
        ) as warning:
            self.controller.save_output()

        warning.assert_called_once()

        self.assertEqual(
            self.window.output.toPlainText(),
            "Output"
        )

    def test_empty_output_no_dialog(self):
        self.window.output.clear()

        with patch(
            "archon_output_export."
            "QFileDialog.getSaveFileName"
        ) as dialog:
            self.controller.save_output()

        dialog.assert_not_called()

    def test_quick_command_preserved(self):
        self.assertIsNotNone(
            self.window.quick_command
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
