import os
import sys
import json
import sqlite3
import unittest

from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtWidgets import QApplication

from archon_workflows import (
    TASKS,
    MAX_STEPS,
    WorkflowDatabase,
    WorkflowDialog,
    validate_workflow,
)


class WorkflowDatabaseTests(unittest.TestCase):

    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row

        self.database = WorkflowDatabase(
            self.connection
        )

    def tearDown(self):
        self.connection.close()

    def test_empty_database(self):
        self.assertEqual(self.database.records(), [])

    def test_create(self):
        workflow_id = self.database.create("System")

        self.assertEqual(
            self.database.get(workflow_id)["name"],
            "System"
        )

    def test_default_steps(self):
        workflow_id = self.database.create("System")

        self.assertEqual(
            json.loads(
                self.database.get(workflow_id)["steps"]
            ),
            []
        )

    def test_default_stop_on_error(self):
        workflow_id = self.database.create("System")

        self.assertEqual(
            self.database.get(workflow_id)["stop_on_error"],
            1
        )

    def test_order_preserved(self):
        steps = ["Disk usage", "Memory usage"]

        workflow_id = self.database.create(
            "System", steps
        )

        self.assertEqual(
            json.loads(
                self.database.get(workflow_id)["steps"]
            ),
            steps
        )

    def test_duplicate(self):
        original = self.database.create(
            "System", ["Disk usage"]
        )

        duplicate = self.database.duplicate(
            original, "Copy"
        )

        self.assertNotEqual(original, duplicate)

        self.assertEqual(
            self.database.get(original)["steps"],
            self.database.get(duplicate)["steps"]
        )

    def test_update(self):
        workflow_id = self.database.create("System")

        self.database.update(
            workflow_id,
            "Updated",
            ["CPU information"],
            False
        )

        record = self.database.get(workflow_id)

        self.assertEqual(record["name"], "Updated")
        self.assertEqual(record["stop_on_error"], 0)

    def test_delete(self):
        workflow_id = self.database.create("System")
        self.database.delete(workflow_id)

        self.assertIsNone(
            self.database.get(workflow_id)
        )

    def test_duplicate_name_rejected(self):
        self.database.create("System")

        with self.assertRaises(sqlite3.IntegrityError):
            self.database.create("system")

    def test_invalid_name(self):
        with self.assertRaises(ValueError):
            validate_workflow("", [])

    def test_long_name(self):
        with self.assertRaises(ValueError):
            validate_workflow("X" * 101, [])

    def test_invalid_steps_type(self):
        with self.assertRaises(ValueError):
            validate_workflow("System", "Disk usage")

    def test_unknown_task(self):
        with self.assertRaises(ValueError):
            validate_workflow("System", ["Unknown"])

    def test_step_limit(self):
        with self.assertRaises(ValueError):
            validate_workflow(
                "System",
                ["Disk usage"] * (MAX_STEPS + 1)
            )

    def test_repeated_task_allowed(self):
        _, steps = validate_workflow(
            "System",
            ["Disk usage", "Disk usage"]
        )

        self.assertEqual(len(steps), 2)

    def test_schema_reinitialization(self):
        workflow_id = self.database.create("System")

        second = WorkflowDatabase(self.connection)

        self.assertIsNotNone(second.get(workflow_id))

    def test_existing_tables_preserved(self):
        self.connection.execute("""
            CREATE TABLE example (value TEXT)
        """)

        self.connection.execute("""
            INSERT INTO example VALUES ('preserved')
        """)

        WorkflowDatabase(self.connection)

        result = self.connection.execute("""
            SELECT value FROM example
        """).fetchone()[0]

        self.assertEqual(result, "preserved")

    def test_task_catalog(self):
        self.assertEqual(len(TASKS), 20)


class WorkflowInterfaceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row

        self.database = WorkflowDatabase(
            self.connection
        )

        self.workflow_id = self.database.create(
            "System",
            ["Disk usage", "Memory usage"]
        )

        self.dialog = WorkflowDialog(
            None,
            self.database
        )

    def tearDown(self):
        self.dialog.dirty = False
        self.dialog.close()
        self.dialog.deleteLater()
        self.app.processEvents()
        self.connection.close()

    def test_load_steps(self):
        self.assertEqual(
            self.dialog.step_names(),
            ["Disk usage", "Memory usage"]
        )

    def test_run_enabled(self):
        self.assertTrue(
            self.dialog.run_button.isEnabled()
        )

    def test_cancel_disabled_when_idle(self):
        self.assertFalse(
            self.dialog.cancel_button.isEnabled()
        )

    def test_move_step(self):
        self.dialog.steps.setCurrentRow(1)
        self.dialog.move_step(-1)

        self.assertEqual(
            self.dialog.step_names(),
            ["Memory usage", "Disk usage"]
        )

    def test_remove_step(self):
        self.dialog.steps.setCurrentRow(0)
        self.dialog.remove_step()

        self.assertEqual(
            self.dialog.step_names(),
            ["Memory usage"]
        )

    def test_add_step(self):
        self.dialog.task_selector.setCurrentText(
            "CPU information"
        )

        self.dialog.add_step()

        self.assertEqual(
            self.dialog.step_names()[-1],
            "CPU information"
        )

    def test_save_steps(self):
        self.dialog.steps.setCurrentRow(0)
        self.dialog.remove_step()
        self.assertTrue(self.dialog.save_workflow())

        record = self.database.get(self.workflow_id)

        self.assertEqual(
            json.loads(record["steps"]),
            ["Memory usage"]
        )

    def test_stop_on_error_persistence(self):
        self.dialog.stop_on_error.setChecked(False)
        self.dialog.save_workflow()

        self.assertEqual(
            self.database.get(
                self.workflow_id
            )["stop_on_error"],
            0
        )

    def test_running_controls(self):
        self.dialog.running = True
        self.dialog.update_controls()

        self.assertFalse(
            self.dialog.run_button.isEnabled()
        )

        self.assertTrue(
            self.dialog.cancel_button.isEnabled()
        )

        self.dialog.running = False

    def test_finish_workflow(self):
        self.dialog.running = True

        self.dialog.finish_workflow("Completed")

        self.assertFalse(self.dialog.running)

        self.assertEqual(
            self.dialog.status.text(),
            "Completed"
        )

    def test_empty_workflow_cannot_run(self):
        self.dialog.steps.clear()
        self.dialog.update_controls()

        self.assertFalse(
            self.dialog.run_button.isEnabled()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
