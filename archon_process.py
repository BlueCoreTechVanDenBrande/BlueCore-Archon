import codecs
import time

from PyQt6.QtCore import QProcess, QTimer
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import (
    QLabel, QPushButton, QMessageBox
)

# ==================================================
# CONFIGURATION
# ==================================================

OUTPUT_ENCODING = "utf-8"
TIMER_INTERVAL_MS = 250
STOP_TIMEOUT_MS = 3000
SHUTDOWN_TIMEOUT_MS = 1000


def format_duration(seconds):
    seconds = max(0, int(seconds))
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)

    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


class ProcessMonitor:
    def __init__(self, controller):
        self.controller = controller
        self.window = controller.window
        self.process = controller.process
        self.output_widget = None
        self.log_message = self.window.log

        self.started_at = None
        self.last_duration = 0
        self.stop_requested = False
        self.force_requested = False
        self.active = False

        self.decoder = self.new_decoder()

        self.status = QLabel("Process: Idle")
        self.status.setObjectName("subtitle")

        self.duration = QLabel("00:00:00")
        self.duration.setObjectName("subtitle")

        self.stop_button = QPushButton("Stop")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop)

        self.force_button = QPushButton("Force stop")
        self.force_button.setEnabled(False)
        self.force_button.clicked.connect(self.force_stop)

        self.timer = QTimer(self.window)
        self.timer.setInterval(TIMER_INTERVAL_MS)
        self.timer.timeout.connect(self.update_duration)

        self.stop_timer = QTimer(self.window)
        self.stop_timer.setSingleShot(True)
        self.stop_timer.timeout.connect(self.stop_timeout)

        self.process.stateChanged.connect(self.state_changed)

    @staticmethod
    def new_decoder():
        return codecs.getincrementaldecoder(
            OUTPUT_ENCODING
        )(errors="replace")

    def build_controls(self, toolbar):
        toolbar.addWidget(self.stop_button)
        toolbar.addWidget(self.force_button)
        toolbar.addWidget(self.status)
        toolbar.addWidget(self.duration)

    def prepare(self):
        self.decoder = self.new_decoder()
        self.started_at = time.monotonic()
        self.last_duration = 0
        self.stop_requested = False
        self.force_requested = False
        self.active = True

        self.stop_timer.stop()
        self.duration.setText("00:00:00")
        self.status.setText("Process: Starting")
        self.timer.start()

    def elapsed(self):
        if self.started_at is None:
            return self.last_duration

        return max(
            0, time.monotonic() - self.started_at
        )

    def update_duration(self):
        self.duration.setText(
            format_duration(self.elapsed())
        )

    def state_changed(self, state):
        running = state == QProcess.ProcessState.Running
        busy = state != QProcess.ProcessState.NotRunning

        self.stop_button.setEnabled(
            running and not self.stop_requested
        )
        self.force_button.setEnabled(running)

        if running:
            self.status.setText("Process: Running")
        elif busy:
            self.status.setText("Process: Starting")

        self.controller.update_controls()

    def append_output(self, text):
        if not text:
            return

        output = self.output_widget
        if output is None:
            output = self.window.output
        scrollbar = output.verticalScrollBar()

        follow = (
            scrollbar.value() >= scrollbar.maximum() - 4
        )

        old_position = scrollbar.value()

        cursor = QTextCursor(output.document())
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertText(text)

        if follow:
            scrollbar.setValue(scrollbar.maximum())
        else:
            scrollbar.setValue(old_position)

    def read_output(self):
        data = bytes(
            self.process.readAllStandardOutput()
        )

        if data:
            self.append_output(
                self.decoder.decode(data, final=False)
            )

    def flush_output(self):
        self.read_output()
        self.append_output(
            self.decoder.decode(b"", final=True)
        )
        self.decoder = self.new_decoder()

    def stop(self):
        if not self.controller.busy():
            return

        self.stop_requested = True
        self.stop_button.setEnabled(False)
        self.status.setText("Process: Stopping")

        self.log_message("Stop requested.")
        self.process.terminate()

        if self.controller.busy():
            self.stop_timer.start(STOP_TIMEOUT_MS)

    def stop_timeout(self):
        if self.controller.busy():
            self.status.setText(
                "Process: Still running"
            )
            self.log_message(
                "Process did not stop. "
                "Force stop is available."
            )

    def force_stop(self):
        if not self.controller.busy():
            return

        answer = QMessageBox.question(
            self.window,
            "Force stop",
            "Forcefully terminate the running process?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.force_requested = True
        self.stop_timer.stop()
        self.status.setText("Process: Force stopping")
        self.log_message("Force stop requested.")
        self.process.kill()

    def complete(self, exit_code, exit_status):
        self.flush_output()

        self.last_duration = self.elapsed()
        self.started_at = None
        self.active = False

        self.timer.stop()
        self.stop_timer.stop()

        self.stop_button.setEnabled(False)
        self.force_button.setEnabled(False)
        self.update_duration()

        if self.force_requested:
            result = "Force stopped"
        elif self.stop_requested:
            result = "Stopped"
        elif exit_status == QProcess.ExitStatus.CrashExit:
            result = "Crashed"
        elif exit_code == 0:
            result = "Completed"
        else:
            result = f"Exit code {exit_code}"

        self.status.setText(f"Process: {result}")

        self.log_message(
            f"Process finished: {exit_code} ({result})"
        )

        self.log_message(
            f"Duration: {format_duration(self.last_duration)}"
        )

        self.controller.update_controls()

    def failed(self, error):
        self.log_message(
            f"Process error: {self.process.errorString()}"
        )

        if error == QProcess.ProcessError.FailedToStart:
            self.last_duration = self.elapsed()
            self.started_at = None
            self.active = False

            self.timer.stop()
            self.stop_timer.stop()

            self.stop_button.setEnabled(False)
            self.force_button.setEnabled(False)

            self.status.setText(
                "Process: Failed to start"
            )
            self.update_duration()

        self.controller.update_controls()

    def shutdown(self):
        self.timer.stop()
        self.stop_timer.stop()

        if self.controller.busy():
            self.process.terminate()

            if not self.process.waitForFinished(
                SHUTDOWN_TIMEOUT_MS
            ):
                self.process.kill()
                self.process.waitForFinished(
                    SHUTDOWN_TIMEOUT_MS
                )
