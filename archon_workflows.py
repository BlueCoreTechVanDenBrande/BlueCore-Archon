import json
import sqlite3

from PyQt6.QtCore import Qt, QProcess, QTimer
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QComboBox,
    QCheckBox,
    QPlainTextEdit,
    QProgressBar,
    QInputDialog,
    QMessageBox,
)


# ==================================================
# CONFIGURATION
# ==================================================

MAX_STEPS = 50
MAX_NAME_LENGTH = 100
MAX_OUTPUT_BLOCKS = 5000
WINDOW_WIDTH = 950
WINDOW_HEIGHT = 650
STEP_TIMEOUT_MS = 60000
STEP_LIST_MIN_HEIGHT = 140

TASKS = {
    "System information": ("uname", "-a"),
    "Operating system": ("cat", "/etc/os-release"),
    "System uptime": ("uptime",),
    "Memory usage": ("free", "-h"),
    "Disk usage": ("df", "-h"),
    "Storage devices": ("lsblk",),
    "CPU information": ("lscpu",),
    "PCI hardware": ("lspci",),
    "USB hardware": ("lsusb",),
    "Current user": ("id",),
    "Current directory": ("pwd",),
    "System date": ("date",),
    "Kernel version": ("uname", "-r"),
    "Python version": ("python3", "--version"),
    "Git version": ("git", "--version"),
    "Filesystem usage": ("df", "-i"),
    "Load averages": ("cat", "/proc/loadavg"),
    "Memory information": ("cat", "/proc/meminfo"),
    "Mounted filesystems": ("findmnt",),
    "Available shells": ("cat", "/etc/shells"),
}


# ==================================================
# WORKFLOW STORAGE
# ==================================================

def validate_workflow(name, steps):
    name = name.strip()

    if not name or len(name) > MAX_NAME_LENGTH:
        raise ValueError("Invalid workflow name.")

    if not isinstance(steps, list):
        raise ValueError("Invalid workflow steps.")

    if len(steps) > MAX_STEPS:
        raise ValueError("Too many workflow steps.")

    if any(
        not isinstance(step, str) or step not in TASKS
        for step in steps
    ):
        raise ValueError("Unknown maintenance task.")

    return name, list(steps)


class WorkflowDatabase:

    def __init__(self, connection):
        self.connection = connection

        with self.connection:
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS workflows (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    steps TEXT NOT NULL DEFAULT '[]',
                    stop_on_error INTEGER NOT NULL DEFAULT 1
                )
            """)

    def records(self):
        return self.connection.execute("""
            SELECT * FROM workflows
            ORDER BY name COLLATE NOCASE
        """).fetchall()

    def get(self, workflow_id):
        return self.connection.execute("""
            SELECT * FROM workflows WHERE id = ?
        """, (workflow_id,)).fetchone()

    def create(self, name, steps=None, stop_on_error=True):
        name, steps = validate_workflow(
            name,
            [] if steps is None else steps
        )

        with self.connection:
            cursor = self.connection.execute("""
                INSERT INTO workflows
                    (name, steps, stop_on_error)
                VALUES (?, ?, ?)
            """, (
                name,
                json.dumps(steps),
                int(bool(stop_on_error))
            ))

        return cursor.lastrowid

    def update(self, workflow_id, name, steps, stop_on_error):
        name, steps = validate_workflow(name, steps)

        with self.connection:
            cursor = self.connection.execute("""
                UPDATE workflows
                SET name = ?, steps = ?, stop_on_error = ?
                WHERE id = ?
            """, (
                name,
                json.dumps(steps),
                int(bool(stop_on_error)),
                workflow_id
            ))

            if cursor.rowcount != 1:
                raise ValueError("Workflow not found.")

    def delete(self, workflow_id):
        with self.connection:
            self.connection.execute("""
                DELETE FROM workflows WHERE id = ?
            """, (workflow_id,))

    def duplicate(self, workflow_id, name):
        record = self.get(workflow_id)

        if record is None:
            raise ValueError("Workflow not found.")

        return self.create(
            name,
            json.loads(record["steps"]),
            bool(record["stop_on_error"])
        )


# ==================================================
# WORKFLOW INTERFACE
# ==================================================

class WorkflowDialog(QDialog):

    def __init__(self, parent, database):
        super().__init__(parent)

        self.database = database
        self.running = False
        self.cancelled = False
        self.failed_steps = 0
        self.current_step = 0
        self.pending_steps = []
        self.stop_on_failure = True
        self.step_failed = False
        self.timed_out = False
        self.dirty = False
        self.loading = False

        self.setWindowTitle(
            "BlueCore Archon - Maintenance Workflows"
        )

        self.resize(WINDOW_WIDTH, WINDOW_HEIGHT)

        root = QVBoxLayout(self)

        heading = QLabel("Maintenance workflows")
        heading.setObjectName("heading")
        root.addWidget(heading)

        columns = QHBoxLayout()

        left = QVBoxLayout()
        right = QVBoxLayout()

        self.workflow_list = QListWidget()
        left.addWidget(QLabel("Saved workflows"))
        left.addWidget(self.workflow_list, 1)

        self.new_button = QPushButton("+ New workflow")
        self.rename_button = QPushButton("Rename")
        self.duplicate_button = QPushButton("Duplicate")
        self.delete_button = QPushButton("Delete")

        for button in (
            self.new_button,
            self.rename_button,
            self.duplicate_button,
            self.delete_button
        ):
            left.addWidget(button)

        self.steps = QListWidget()
        self.steps.setMinimumHeight(STEP_LIST_MIN_HEIGHT)

        right.addWidget(QLabel("Ordered maintenance steps"))
        right.addWidget(self.steps, 1)

        task_row = QHBoxLayout()

        self.task_selector = QComboBox()
        self.task_selector.addItems(list(TASKS))

        self.add_step_button = QPushButton("+ Add step")

        task_row.addWidget(self.task_selector, 1)
        task_row.addWidget(self.add_step_button)

        right.addLayout(task_row)

        step_controls = QHBoxLayout()

        self.up_button = QPushButton("Move up")
        self.down_button = QPushButton("Move down")
        self.remove_button = QPushButton("Remove step")

        for button in (
            self.up_button,
            self.down_button,
            self.remove_button
        ):
            step_controls.addWidget(button)

        right.addLayout(step_controls)

        self.stop_on_error = QCheckBox("Stop on error")
        self.stop_on_error.setChecked(True)

        right.addWidget(self.stop_on_error)

        self.save_button = QPushButton("Save workflow")
        right.addWidget(self.save_button)

        columns.addLayout(left, 1)
        columns.addLayout(right, 2)

        root.addLayout(columns, 2)

        self.status = QLabel("Ready")
        root.addWidget(self.status)

        self.progress = QProgressBar()
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        root.addWidget(self.progress)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setMaximumBlockCount(MAX_OUTPUT_BLOCKS)

        root.addWidget(self.output, 2)

        controls = QHBoxLayout()

        self.run_button = QPushButton("Run workflow")
        self.run_button.setObjectName("primary")

        self.cancel_button = QPushButton("Cancel execution")
        self.close_button = QPushButton("Close")

        controls.addWidget(self.run_button)
        controls.addWidget(self.cancel_button)
        controls.addStretch()
        controls.addWidget(self.close_button)

        root.addLayout(controls)

        self.process = QProcess(self)

        self.process.setProcessChannelMode(
            QProcess.ProcessChannelMode.MergedChannels
        )

        self.process.readyReadStandardOutput.connect(
            self.read_output
        )

        self.process.finished.connect(self.step_finished)
        self.process.errorOccurred.connect(self.process_error)
        self.process.started.connect(
            self.process.closeWriteChannel
        )

        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self.step_timeout)

        self.workflow_list.currentItemChanged.connect(
            self.load_selected
        )

        self.steps.currentRowChanged.connect(
            self.update_controls
        )

        self.new_button.clicked.connect(self.create_workflow)
        self.rename_button.clicked.connect(self.rename_workflow)
        self.duplicate_button.clicked.connect(
            self.duplicate_workflow
        )
        self.delete_button.clicked.connect(self.delete_workflow)

        self.add_step_button.clicked.connect(self.add_step)
        self.remove_button.clicked.connect(self.remove_step)

        self.up_button.clicked.connect(
            lambda: self.move_step(-1)
        )

        self.down_button.clicked.connect(
            lambda: self.move_step(1)
        )

        self.stop_on_error.toggled.connect(self.mark_dirty)

        self.save_button.clicked.connect(self.save_workflow)
        self.run_button.clicked.connect(self.run_workflow)
        self.cancel_button.clicked.connect(self.cancel_workflow)
        self.close_button.clicked.connect(self.close)

        self.refresh()

    def selected_id(self):
        item = self.workflow_list.currentItem()

        if item is None:
            return None

        return item.data(Qt.ItemDataRole.UserRole)

    def step_names(self):
        return [
            self.steps.item(index).text()
            for index in range(self.steps.count())
        ]

    def mark_dirty(self, *_args):
        if not self.loading:
            self.dirty = True

        self.update_controls()

    def refresh(self, selected_id=None):
        previous = self.workflow_list.blockSignals(True)

        self.workflow_list.clear()

        target = -1

        for record in self.database.records():
            self.workflow_list.addItem(record["name"])

            index = self.workflow_list.count() - 1

            self.workflow_list.item(index).setData(
                Qt.ItemDataRole.UserRole,
                record["id"]
            )

            if record["id"] == selected_id:
                target = index

        if target < 0 and self.workflow_list.count():
            target = 0

        self.workflow_list.setCurrentRow(target)
        self.workflow_list.blockSignals(previous)

        self.load_selected()

    def load_selected(self, *_args):
        self.loading = True

        try:
            self.steps.clear()

            record = self.database.get(self.selected_id())

            if record is not None:
                self.steps.addItems(
                    json.loads(record["steps"])
                )

                self.stop_on_error.setChecked(
                    bool(record["stop_on_error"])
                )
            else:
                self.stop_on_error.setChecked(True)

            self.dirty = False

        finally:
            self.loading = False

        self.update_controls()

    def update_controls(self, *_args):
        selected = self.selected_id() is not None
        editable = selected and not self.running
        row = self.steps.currentRow()

        self.workflow_list.setEnabled(not self.running)
        self.new_button.setEnabled(not self.running)

        for button in (
            self.rename_button,
            self.duplicate_button,
            self.delete_button,
            self.save_button,
            self.task_selector,
            self.stop_on_error,
            self.steps
        ):
            button.setEnabled(editable)

        self.add_step_button.setEnabled(
            editable and self.steps.count() < MAX_STEPS
        )

        self.remove_button.setEnabled(
            editable and row >= 0
        )

        self.up_button.setEnabled(
            editable and row > 0
        )

        self.down_button.setEnabled(
            editable
            and 0 <= row < self.steps.count() - 1
        )

        self.run_button.setEnabled(
            editable and self.steps.count() > 0
        )

        self.cancel_button.setEnabled(self.running)
        self.close_button.setEnabled(not self.running)

    def show_error(self, error):
        QMessageBox.warning(
            self,
            "Workflow error",
            str(error)
        )

    def request_name(self, title, default=""):
        name, accepted = QInputDialog.getText(
            self,
            title,
            "Workflow name:",
            text=default
        )

        return name if accepted else None

    def create_workflow(self):
        name = self.request_name("New workflow")

        if name is None:
            return

        try:
            workflow_id = self.database.create(name)
            self.refresh(workflow_id)
        except (ValueError, sqlite3.Error) as error:
            self.show_error(error)

    def rename_workflow(self):
        record = self.database.get(self.selected_id())

        if record is None:
            return

        name = self.request_name(
            "Rename workflow",
            record["name"]
        )

        if name is None:
            return

        try:
            self.database.update(
                record["id"],
                name,
                self.step_names(),
                self.stop_on_error.isChecked()
            )

            self.refresh(record["id"])

        except (ValueError, sqlite3.Error) as error:
            self.show_error(error)

    def duplicate_workflow(self):
        record = self.database.get(self.selected_id())

        if record is None:
            return

        name = self.request_name(
            "Duplicate workflow",
            record["name"][:95] + " Copy"
        )

        if name is None:
            return

        try:
            workflow_id = self.database.create(
                name,
                self.step_names(),
                self.stop_on_error.isChecked()
            )

            self.refresh(workflow_id)

        except (ValueError, sqlite3.Error) as error:
            self.show_error(error)

    def delete_workflow(self):
        workflow_id = self.selected_id()

        if workflow_id is None:
            return

        answer = QMessageBox.question(
            self,
            "Delete workflow",
            "Delete the selected workflow?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer == QMessageBox.StandardButton.Yes:
            self.database.delete(workflow_id)
            self.refresh()

    def add_step(self):
        if self.running or self.selected_id() is None:
            return

        if self.steps.count() >= MAX_STEPS:
            return

        self.steps.addItem(
            self.task_selector.currentText()
        )

        self.steps.setCurrentRow(
            self.steps.count() - 1
        )

        self.mark_dirty()

    def remove_step(self):
        row = self.steps.currentRow()

        if not self.running and row >= 0:
            self.steps.takeItem(row)
            self.mark_dirty()

    def move_step(self, offset):
        row = self.steps.currentRow()
        destination = row + offset

        if self.running or row < 0:
            return

        if not 0 <= destination < self.steps.count():
            return

        item = self.steps.takeItem(row)
        self.steps.insertItem(destination, item)
        self.steps.setCurrentRow(destination)
        self.mark_dirty()

    def save_workflow(self):
        record = self.database.get(self.selected_id())

        if record is None:
            return False

        try:
            self.database.update(
                record["id"],
                record["name"],
                self.step_names(),
                self.stop_on_error.isChecked()
            )

            self.dirty = False
            self.status.setText("Workflow saved")

            return True

        except (ValueError, sqlite3.Error) as error:
            self.show_error(error)
            return False

    def log(self, text):
        self.output.appendPlainText(str(text))

    def run_workflow(self):
        if self.running:
            return

        steps = self.step_names()

        if not steps:
            return

        preview = "\n".join(
            f"{index}. {' '.join(TASKS[step])}"
            for index, step in enumerate(steps, 1)
        )

        answer = QMessageBox.question(
            self,
            "Review maintenance workflow",
            preview + "\n\nRun these maintenance checks?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        if not self.save_workflow():
            return

        self.pending_steps = steps
        self.current_step = 0
        self.failed_steps = 0
        self.cancelled = False
        self.running = True

        self.stop_on_failure = (
            self.stop_on_error.isChecked()
        )

        self.progress.setRange(0, len(steps))
        self.progress.setValue(0)

        self.output.clear()
        self.log("[ARCHON] Maintenance workflow started.")

        self.update_controls()
        self.next_step()

    def next_step(self):
        if not self.running:
            return

        if self.cancelled:
            self.finish_workflow("Cancelled")
            return

        if self.current_step >= len(self.pending_steps):
            result = (
                "Completed with errors"
                if self.failed_steps
                else "Completed"
            )

            self.finish_workflow(result)
            return

        task = self.pending_steps[self.current_step]
        arguments = TASKS[task]

        self.step_failed = False
        self.timed_out = False

        self.status.setText(
            f"Step {self.current_step + 1}/"
            f"{len(self.pending_steps)}: {task}"
        )

        self.log("")
        self.log(
            f"[{self.current_step + 1}] {task}"
        )

        self.log("$ " + " ".join(arguments))
        self.output.moveCursor(
            self.output.textCursor().MoveOperation.End
        )
        self.output.insertPlainText(chr(10))

        self.timeout.start(STEP_TIMEOUT_MS)

        self.process.start(
            arguments[0],
            list(arguments[1:])
        )

    def read_output(self):
        data = bytes(
            self.process.readAllStandardOutput()
        )

        if data:
            self.output.moveCursor(
                self.output.textCursor()
                .MoveOperation.End
            )

            self.output.insertPlainText(
                data.decode("utf-8", errors="replace")
            )

    def step_finished(self, exit_code, exit_status):
        if not self.running:
            return

        self.timeout.stop()
        self.read_output()

        if self.cancelled:
            self.finish_workflow("Cancelled")
            return

        success = (
            exit_code == 0
            and not self.timed_out
            and exit_status
            == QProcess.ExitStatus.NormalExit
        )

        self.complete_step(success, exit_code)

    def complete_step(self, success, exit_code):
        if self.step_failed or not self.running:
            return

        self.step_failed = True

        self.current_step += 1
        self.progress.setValue(self.current_step)

        if success:
            self.log("[RESULT] Completed")
        else:
            self.failed_steps += 1

            self.log(
                f"[RESULT] Failed, exit code: {exit_code}"
            )

            if self.stop_on_failure:
                self.finish_workflow("Stopped on error")
                return

        QTimer.singleShot(0, self.next_step)

    def process_error(self, error):
        if not self.running:
            return

        if error == QProcess.ProcessError.FailedToStart:
            self.timeout.stop()

            self.log(
                "[ERROR] " + self.process.errorString()
            )

            if self.cancelled:
                self.finish_workflow("Cancelled")
            else:
                self.complete_step(False, "Unavailable")

    def step_timeout(self):
        if not self.running:
            return

        self.timed_out = True
        self.log("[ERROR] Maintenance step timed out.")

        if self.process.state() != (
            QProcess.ProcessState.NotRunning
        ):
            self.process.kill()

    def cancel_workflow(self):
        if not self.running:
            return

        self.cancelled = True
        self.timeout.stop()

        if self.process.state() != (
            QProcess.ProcessState.NotRunning
        ):
            self.process.kill()
        else:
            self.finish_workflow("Cancelled")

    def finish_workflow(self, result):
        self.timeout.stop()
        self.running = False

        self.status.setText(result)

        self.log("")
        self.log(f"[ARCHON] Workflow: {result}")

        self.log(
            f"Steps processed: {self.current_step}/"
            f"{len(self.pending_steps)}"
        )

        self.log(f"Failed steps: {self.failed_steps}")

        self.update_controls()

    def closeEvent(self, event):
        if self.running:
            event.ignore()
            return

        if self.dirty:
            answer = QMessageBox.question(
                self,
                "Unsaved workflow",
                "Save workflow changes before closing?",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save
            )

            if answer == QMessageBox.StandardButton.Cancel:
                event.ignore()
                return

            if answer == QMessageBox.StandardButton.Save:
                if not self.save_workflow():
                    event.ignore()
                    return

        event.accept()


# ==================================================
# MAIN WINDOW INTEGRATION
# ==================================================

class WorkflowController:

    def __init__(self, window):
        self.window = window

        self.database = WorkflowDatabase(
            window.db.connection
        )

        self.button = QPushButton("Workflows")

        self.button.setToolTip(
            "Create and run local maintenance workflows"
        )

        self.button.clicked.connect(self.show)

        window.workflow_toolbar.addWidget(self.button)

    def show(self):
        dialog = WorkflowDialog(
            self.window,
            self.database
        )

        dialog.exec()
        dialog.deleteLater()
