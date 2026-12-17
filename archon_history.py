import sqlite3
import time

from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QProcess
from archon_history_filters import HistoryFilters
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QMessageBox,
)

# ==================================================
# CONFIGURATION
# ==================================================

HISTORY_DATABASE = "archon_history.db"
HISTORY_WINDOW_WIDTH = 1100
HISTORY_WINDOW_HEIGHT = 550
HISTORY_DISPLAY_LIMIT = 1000

COLUMNS = (
    "Started",
    "Command name",
    "Command",
    "Working directory",
    "Duration",
    "Exit code",
    "Status",
)


def timestamp():
    return datetime.now().astimezone().isoformat(
        timespec="seconds"
    )


def format_duration(seconds):
    seconds = max(0, int(seconds))

    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)

    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


class HistoryDatabase:

    def __init__(self, filename):
        self.connection = sqlite3.connect(filename)
        self.connection.row_factory = sqlite3.Row

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS execution_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                command_name TEXT NOT NULL,
                command TEXT NOT NULL,
                working_directory TEXT NOT NULL,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                duration REAL,
                exit_code INTEGER,
                status TEXT NOT NULL
            )
        """)

        self.connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_history_started
            ON execution_history(started_at)
        """)

        self.connection.commit()

    def begin(self, name, command, directory):
        cursor = self.connection.execute("""
            INSERT INTO execution_history (
                command_name,
                command,
                working_directory,
                started_at,
                status
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            name,
            command,
            directory,
            timestamp(),
            "Running",
        ))

        self.connection.commit()

        return cursor.lastrowid

    def finish(
        self,
        record_id,
        duration,
        exit_code,
        status
    ):
        self.connection.execute("""
            UPDATE execution_history
            SET finished_at = ?,
                duration = ?,
                exit_code = ?,
                status = ?
            WHERE id = ?
              AND status = 'Running'
        """, (
            timestamp(),
            max(0, duration),
            exit_code,
            status,
            record_id,
        ))

        self.connection.commit()

    def records(self, limit=HISTORY_DISPLAY_LIMIT):
        limit = max(1, int(limit))

        return self.connection.execute("""
            SELECT *
            FROM execution_history
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

    def count(self):
        return self.connection.execute("""
            SELECT COUNT(*)
            FROM execution_history
        """).fetchone()[0]

    def clear(self):
        self.connection.execute("""
            DELETE FROM execution_history
            WHERE status != 'Running'
        """)

        self.connection.commit()

    def close(self):
        self.connection.close()


class HistoryDialog(QDialog):

    def __init__(self, parent, database):
        super().__init__(parent)

        self.database = database
        self.reuse_record = None

        self.setWindowTitle(
            "BlueCore Archon - Execution History"
        )

        self.resize(
            HISTORY_WINDOW_WIDTH,
            HISTORY_WINDOW_HEIGHT
        )

        root = QVBoxLayout(self)

        self.summary = QLabel()
        root.addWidget(self.summary)

        self.table = QTableWidget(
            0, len(COLUMNS)
        )

        self.table.setHorizontalHeaderLabels(
            COLUMNS
        )

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.table.setAlternatingRowColors(True)

        header = self.table.horizontalHeader()

        header.setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )

        header.setSectionResizeMode(
            2, QHeaderView.ResizeMode.Stretch
        )

        self.table.setColumnWidth(0, 175)
        self.table.setColumnWidth(1, 145)
        self.table.setColumnWidth(3, 180)
        self.table.setColumnWidth(4, 85)
        self.table.setColumnWidth(5, 75)
        self.table.setColumnWidth(6, 110)

        root.addWidget(self.table, 1)

        self.filters = HistoryFilters(
            self, root
        )

        controls = QHBoxLayout()

        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh)

        clear = QPushButton("Clear history")
        clear.clicked.connect(self.clear_history)

        close = QPushButton("Close")
        close.clicked.connect(self.accept)

        controls.addWidget(refresh)
        controls.addWidget(clear)
        controls.addWidget(self.filters.copy_button)
        controls.addWidget(self.filters.reuse_button)
        controls.addStretch()
        controls.addWidget(close)

        root.addLayout(controls)

        self.refresh()

    def refresh(self):
        records = self.database.records()

        self.table.clearSelection()
        self.table.setCurrentCell(-1, -1)

        self.table.setRowCount(len(records))

        for row, record in enumerate(records):
            duration = record["duration"]

            values = (
                record["started_at"],
                record["command_name"],
                record["command"],
                record["working_directory"],
                format_duration(duration)
                if duration is not None else "-",
                str(record["exit_code"])
                if record["exit_code"] is not None
                else "-",
                record["status"],
            )

            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setToolTip(str(value))

                self.table.setItem(
                    row, column, item
                )

        self.filters.set_records(records)

    def clear_history(self):
        answer = QMessageBox.question(
            self,
            "Clear execution history",
            "Delete all completed history records?\n\n"
            "Saved commands and profiles will not "
            "be affected.",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer == QMessageBox.StandardButton.Yes:
            self.database.clear()
            self.refresh()


class HistoryController:

    def __init__(self, controller):
        self.controller = controller
        self.window = controller.window

        self.database = None
        self.record_id = None
        self.started_at = None
        self.button = None

        try:
            database_info = (
                self.window.db.connection
                .execute("PRAGMA database_list")
                .fetchone()
            )

            filename = database_info[2]

            if not filename:
                history_path = ":memory:"
            else:
                history_path = str(
                    Path(filename).parent
                    / HISTORY_DATABASE
                )

            self.database = HistoryDatabase(
                history_path
            )

        except (sqlite3.Error, AttributeError) as error:
            self.window.log(
                "History unavailable: " + str(error)
            )

    def build_controls(self, layout):
        self.button = QPushButton("History")

        self.button.setToolTip(
            "View previous command executions"
        )

        self.button.clicked.connect(self.show)

        self.button.setEnabled(
            self.database is not None
        )

        layout.addWidget(self.button)

    def begin(self, name, command, directory):
        if self.database is None:
            return

        try:
            self.record_id = self.database.begin(
                name,
                command,
                directory
            )

            self.started_at = time.monotonic()

        except sqlite3.Error as error:
            self.record_id = None

            self.window.log(
                "History write failed: " + str(error)
            )

    def finish(self, exit_code, status):
        if (
            self.database is None
            or self.record_id is None
        ):
            return

        duration = (
            time.monotonic() - self.started_at
        )

        try:
            self.database.finish(
                self.record_id,
                duration,
                exit_code,
                status
            )

        except sqlite3.Error as error:
            self.window.log(
                "History update failed: " + str(error)
            )

        finally:
            self.record_id = None
            self.started_at = None

    def complete(self, exit_code, exit_status):
        monitor = self.controller.monitor

        if monitor.force_requested:
            status = "Force stopped"

        elif monitor.stop_requested:
            status = "Stopped"

        elif exit_status == QProcess.ExitStatus.CrashExit:
            status = "Crashed"

        elif exit_code == 0:
            status = "Completed"

        else:
            status = "Failed"

        self.finish(exit_code, status)

    def failed(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.finish(None, "Failed to start")

    def show(self):
        if self.database is None:
            return

        dialog = HistoryDialog(
            self.window,
            self.database
        )

        dialog.exec()

        if dialog.reuse_record is not None:
            self.reuse_command(dialog.reuse_record)

    def reuse_command(self, record):
        from archon_history_reuse import review_history_command

        return review_history_command(
            self.window, record
        )

    def shutdown(self):
        if self.record_id is not None:
            self.finish(None, "Interrupted")

        if self.database is not None:
            self.database.close()
            self.database = None
