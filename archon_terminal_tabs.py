from PyQt6.QtCore import QProcess
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPlainTextEdit,
    QTabWidget,
    QTabBar,
    QPushButton,
    QMessageBox,
)

from archon_process import ProcessMonitor
from archon_history import HistoryController


# ==================================================
# CONFIGURATION
# ==================================================

MAX_TERMINALS = 8
MAX_OUTPUT_BLOCKS = 5000
TERMINAL_PREFIX = "Terminal"


# ==================================================
# EXECUTION SESSION
# ==================================================

class TerminalSession:

    def __init__(self, manager, number, original=False):
        self.manager = manager
        self.controller = manager.controller
        self.window = manager.window
        self.number = number
        self.original = original

        self.page = QWidget()
        self.layout = QVBoxLayout(self.page)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(4)

        self.controls = QHBoxLayout()

        if original:
            self.output = self.window.output
            self.process = self.controller.process
            self.monitor = self.controller.monitor
            self.history = self.controller.history

            self.monitor.controller = self
            self.history.controller = self

        else:
            self.output = QPlainTextEdit()
            self.output.setReadOnly(True)
            self.output.setMaximumBlockCount(
                MAX_OUTPUT_BLOCKS
            )

            self.process = QProcess(self.window)

            self.process.setProcessChannelMode(
                QProcess.ProcessChannelMode.MergedChannels
            )

            self.monitor = ProcessMonitor(self)

            self.history = HistoryController(self)

            # All terminals share the same history database,
            # but maintain independent active record IDs.

            shared = manager.sessions[0].history.database

            if self.history.database is not None:
                self.history.database.close()

            self.history.database = shared

            self.process.readyReadStandardOutput.connect(
                self.monitor.read_output
            )

            self.process.finished.connect(
                self.finished
            )

            self.process.errorOccurred.connect(
                self.failed
            )

            self.process.started.connect(
                self.process.closeWriteChannel
            )

        self.monitor.output_widget = self.output
        self.monitor.log_message = self.log

        self.monitor.build_controls(self.controls)
        self.controls.addStretch()

        self.layout.addLayout(self.controls)
        self.layout.addWidget(self.output, 1)

        self.process.stateChanged.connect(
            self.state_changed
        )

    @property
    def name(self):
        return f"{TERMINAL_PREFIX} {self.number}"

    def log(self, message):
        self.output.appendPlainText(
            f"[ARCHON] {message}"
        )

    def busy(self):
        return (
            self.process.state()
            != QProcess.ProcessState.NotRunning
        )

    def update_controls(self):
        self.manager.update_controls()

    def state_changed(self, *_args):
        self.manager.update_controls()

    def finished(self, exit_code, exit_status):
        self.history.complete(exit_code, exit_status)
        self.monitor.complete(exit_code, exit_status)

    def failed(self, error):
        self.history.failed(error)
        self.monitor.failed(error)

    def shutdown(self):
        self.monitor.shutdown()

        if self.history.record_id is not None:
            self.history.finish(None, "Interrupted")

    def dispose(self):
        self.shutdown()

        self.monitor.timer.stop()
        self.monitor.stop_timer.stop()

        self.monitor.timer.deleteLater()
        self.monitor.stop_timer.deleteLater()

        self.process.deleteLater()
        self.page.deleteLater()


# ==================================================
# TERMINAL TAB MANAGER
# ==================================================

class TerminalTabs:

    def __init__(self, window, output_layout):
        self.window = window
        self.controller = window.command_controller

        self.sessions = []
        self.next_number = 1
        self.closing = False

        self.tabs = QTabWidget()

        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(False)
        self.tabs.setDocumentMode(True)

        self.add_button = QPushButton("+")
        self.add_button.setFixedWidth(38)

        self.add_button.setToolTip(
            "Create an independent terminal"
        )

        self.tabs.setCornerWidget(self.add_button)

        self.add_button.clicked.connect(
            self.add_terminal
        )

        original_output = window.output

        output_layout.removeWidget(original_output)

        session = TerminalSession(
            self,
            self.next_number,
            original=True
        )

        self.sessions.append(session)
        self.next_number += 1

        self.tabs.addTab(session.page, session.name)

        # Terminal 1 is permanent.
        # Remove its close button without changing
        # the existing terminal protection logic.

        for side in (
            QTabBar.ButtonPosition.LeftSide,
            QTabBar.ButtonPosition.RightSide,
        ):
            self.tabs.tabBar().setTabButton(
                0, side, None
            )

        output_layout.addWidget(self.tabs, 1)

        self.tabs.currentChanged.connect(
            self.activate
        )

        self.tabs.tabCloseRequested.connect(
            self.close_terminal
        )

        self.activate(0)

    @property
    def active(self):
        index = self.tabs.currentIndex()

        if 0 <= index < len(self.sessions):
            return self.sessions[index]

        return None

    def add_terminal(self):
        if self.closing:
            return None

        if len(self.sessions) >= MAX_TERMINALS:
            return None

        session = TerminalSession(
            self,
            self.next_number
        )

        self.next_number += 1
        self.sessions.append(session)

        index = self.tabs.addTab(
            session.page,
            session.name
        )

        session.log(
            f"{session.name} initialized."
        )

        self.tabs.setCurrentIndex(index)
        self.update_controls()

        return session

    def activate(self, index):
        if not 0 <= index < len(self.sessions):
            return

        session = self.sessions[index]

        self.window.output = session.output

        self.controller.process = session.process
        self.controller.monitor = session.monitor
        self.controller.history = session.history

        exporter = getattr(
            self.window,
            "output_export",
            None
        )

        if exporter is not None:
            exporter.set_output(session.output)

        self.update_controls()

    def update_controls(self):
        if self.closing:
            return

        self.add_button.setEnabled(
            len(self.sessions) < MAX_TERMINALS
        )

        for index, session in enumerate(self.sessions):
            suffix = " [Running]" if session.busy() else ""

            self.tabs.setTabText(
                index,
                session.name + suffix
            )

        self.controller.update_controls()

        quick = getattr(
            self.window,
            "quick_command",
            None
        )

        if quick is not None:
            quick.update_controls()

    def close_terminal(self, index):
        if not 0 <= index < len(self.sessions):
            return False

        session = self.sessions[index]

        # Preserve the original terminal and its
        # compatibility with existing controllers.

        if session.original:
            return False

        if session.busy():
            QMessageBox.information(
                self.window,
                "Terminal is running",
                "Stop the running process before "
                "closing this terminal."
            )

            return False

        previous = self.tabs.blockSignals(True)

        try:
            self.sessions.pop(index)
            self.tabs.removeTab(index)

        finally:
            self.tabs.blockSignals(previous)

        self.activate(self.tabs.currentIndex())

        session.dispose()
        self.update_controls()

        return True

    def shutdown(self):
        if self.closing:
            return

        self.closing = True

        for session in self.sessions:
            session.shutdown()

        # Close the shared history database only once.

        history = self.sessions[0].history
        history.shutdown()

        for session in self.sessions[1:]:
            session.history.database = None
