import os
import sys
import unittest
from unittest.mock import patch as settings_patch

from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtCore import Qt

from PyQt6.QtWidgets import (
    QApplication,
    QTableWidget,
    QTableWidgetItem,
    QPushButton,
)

from archon_database import ArchonDatabase
from BlueCore_Archon import ArchonWindow

from archon_button_view import (
    BUTTON_COLUMNS,
    BUTTON_MIN_HEIGHT,
    DEFAULT_VIEW,
)


class ButtonViewTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = (
            QApplication.instance()
            or QApplication([])
        )

    def setUp(self):
        self.view_settings = settings_patch(
            "archon_button_view.load_view",
            return_value=DEFAULT_VIEW
        )
        self.view_settings.start()
        self.addCleanup(self.view_settings.stop)

        self.view_save = settings_patch(
            "archon_button_view.save_view"
        )
        self.view_save.start()
        self.addCleanup(self.view_save.stop)

        self.db = ArchonDatabase(":memory:")
        self.window = ArchonWindow(self.db)

        self.controller = (
            self.window.command_controller
        )

        self.view = (
            self.window.command_button_view
        )

    def tearDown(self):
        self.window.close()
        self.app.processEvents()

    def populate(self, records):
        table = self.view.table

        table.setRowCount(len(records))

        for row, (cid, name) in enumerate(records):
            item = QTableWidgetItem(name)

            item.setData(
                Qt.ItemDataRole.UserRole,
                cid
            )

            table.setItem(row, 0, item)

        self.view.refresh()

    def test_01_view_exists(self):
        self.assertIsNotNone(self.view)

    def test_02_default_list_view(self):
        self.assertEqual(
            self.view.stack.currentIndex(),
            DEFAULT_VIEW
        )

    def test_03_original_table_preserved(self):
        self.assertIsInstance(
            self.view.table,
            QTableWidget
        )

        self.assertIs(
            self.view.stack.widget(0),
            self.view.table
        )

    def test_04_switch_to_buttons(self):
        self.view.set_view(1)

        self.assertEqual(
            self.view.stack.currentIndex(),
            1
        )

    def test_05_switch_back(self):
        self.view.set_view(1)
        self.view.set_view(0)

        self.assertEqual(
            self.view.stack.currentIndex(),
            0
        )

    def test_06_view_toggle_state(self):
        self.view.set_view(1)

        self.assertTrue(
            self.view.grid_button.isChecked()
        )

        self.assertFalse(
            self.view.list_button.isChecked()
        )

    def test_07_empty_profile(self):
        self.populate([])

        self.assertEqual(
            len(self.view.buttons), 0
        )

    def test_08_generate_button(self):
        self.populate([
            (1, "Disk usage")
        ])

        self.assertIn(
            1, self.view.buttons
        )

    def test_09_button_name(self):
        self.populate([
            (1, "List directory")
        ])

        self.assertEqual(
            self.view.buttons[1].text(),
            "List directory"
        )

    def test_10_multiple_buttons(self):
        self.populate([
            (1, "First"),
            (2, "Second"),
            (3, "Third"),
        ])

        self.assertEqual(
            len(self.view.buttons), 3
        )

    def test_11_duplicate_names(self):
        self.populate([
            (1, "Test"),
            (2, "Test"),
        ])

        self.assertEqual(
            len(self.view.buttons), 2
        )

    def test_12_button_type(self):
        self.populate([
            (1, "Test")
        ])

        self.assertIsInstance(
            self.view.buttons[1],
            QPushButton
        )

    def test_13_button_height(self):
        self.populate([
            (1, "Test")
        ])

        self.assertEqual(
            self.view.buttons[1].minimumHeight(),
            BUTTON_MIN_HEIGHT
        )

    def test_14_grid_columns(self):
        self.populate([
            (i, f"Command {i}")
            for i in range(1, 8)
        ])

        index = self.view.grid.indexOf(
            self.view.buttons[4]
        )

        row, column, _, _ = (
            self.view.grid.getItemPosition(index)
        )

        self.assertEqual(
            (row, column),
            (3 // BUTTON_COLUMNS,
             3 % BUTTON_COLUMNS)
        )

    def test_15_refresh_replaces_buttons(self):
        self.populate([
            (1, "Old")
        ])

        self.populate([
            (2, "New")
        ])

        self.assertNotIn(
            1, self.view.buttons
        )

        self.assertIn(
            2, self.view.buttons
        )

    def test_16_selection(self):
        self.populate([
            (1, "First"),
            (2, "Second"),
        ])

        self.assertTrue(
            self.view.select_command(2)
        )

        self.assertEqual(
            self.view.table.currentRow(),
            1
        )

    def test_17_missing_selection(self):
        self.populate([
            (1, "Test")
        ])

        self.assertFalse(
            self.view.select_command(999)
        )

    def test_18_execution_delegation(self):
        self.populate([
            (1, "Test")
        ])

        with patch.object(
            self.controller,
            "busy",
            return_value=False
        ):
            with patch.object(
                self.controller,
                "run_command"
            ) as run:

                self.view.execute_command(1)
                run.assert_called_once()

    def test_19_busy_execution_blocked(self):
        self.populate([
            (1, "Test")
        ])

        with patch.object(
            self.controller,
            "busy",
            return_value=True
        ):
            with patch.object(
                self.controller,
                "run_command"
            ) as run:

                self.view.execute_command(1)
                run.assert_not_called()

    def test_20_busy_buttons_disabled(self):
        self.populate([
            (1, "Test")
        ])

        with patch.object(
            self.controller,
            "busy",
            return_value=True
        ):
            self.view.update_controls()

        self.assertFalse(
            self.view.buttons[1].isEnabled()
        )

    def test_21_idle_buttons_enabled(self):
        self.populate([
            (1, "Test")
        ])

        with patch.object(
            self.controller,
            "busy",
            return_value=False
        ):
            self.view.update_controls()

        self.assertTrue(
            self.view.buttons[1].isEnabled()
        )

    def test_22_context_menu_enabled(self):
        self.populate([
            (1, "Test")
        ])

        self.assertEqual(
            self.view.buttons[1].contextMenuPolicy(),
            Qt.ContextMenuPolicy.CustomContextMenu
        )

    def test_23_automatic_refresh(self):
        self.populate([
            (1, "Old")
        ])

        self.view.table.item(
            0, 0
        ).setText("Renamed")

        self.app.processEvents()

        self.assertEqual(
            self.view.buttons[1].text(),
            "Renamed"
        )

    def test_24_process_monitor_preserved(self):
        self.assertIsNotNone(
            self.controller.monitor
        )

    def test_25_terminal_preserved(self):
        self.assertIsNotNone(
            self.controller.terminal
        )

    def test_26_version(self):
        self.assertIn(
            "1.1.0",
            self.window.windowTitle()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
