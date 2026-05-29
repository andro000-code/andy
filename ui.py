from __future__ import annotations

from PySide6.QtCore import QThread, Qt, QObject, Signal
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from models import PlatformResult, ProblemStatus, TeamResult
from ssh_client import RemoteResultLoader


SAFE_COLOR = "#a7f3a0"
VULNERABLE_COLOR = "#fca5a5"
UNKNOWN_COLOR = "#d1d5db"


class LoaderWorker(QObject):
    finished = Signal(list)
    failed = Signal(str)

    def __init__(self, loader: RemoteResultLoader) -> None:
        super().__init__()
        self.loader = loader

    def run(self) -> None:
        try:
            results = self.loader.fetch_all()
        except Exception as exc:  # pragma: no cover - UI path
            self.failed.emit(str(exc))
            return

        self.finished.emit(results)


class StatusBox(QFrame):
    def __init__(self, problem: ProblemStatus) -> None:
        super().__init__()
        self.setObjectName("statusBox")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setLineWidth(1)
        self.setMinimumSize(90, 72)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        color, label = self._style_for_value(problem.value)
        self.setStyleSheet(
            f"""
            QFrame#statusBox {{
                background-color: {color};
                border: 1px solid #5b6470;
                border-radius: 10px;
            }}
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)

        number_label = QLabel(f"Problem {problem.number}")
        number_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        number_label.setStyleSheet("font-size: 13px; font-weight: 700;")

        value_label = QLabel(label)
        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        value_label.setStyleSheet("font-size: 12px;")

        layout.addWidget(number_label)
        layout.addWidget(value_label)

    @staticmethod
    def _style_for_value(value: str) -> tuple[str, str]:
        normalized = value.strip()
        if normalized == "0":
            return SAFE_COLOR, "Safe"
        if normalized == "1":
            return VULNERABLE_COLOR, "Vulnerable"
        return UNKNOWN_COLOR, f"Unknown: {normalized or '-'}"


class TeamPanel(QFrame):
    def __init__(self, team: TeamResult) -> None:
        super().__init__()
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet(
            """
            QFrame {
                background: #ffffff;
                border: 1px solid #d4d8dd;
                border-radius: 12px;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        title = QLabel(team.team_name)
        title.setStyleSheet("font-size: 18px; font-weight: 700; color: #1f2937;")
        layout.addWidget(title)

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)

        for index, problem in enumerate(team.problems):
            row = index // 5
            column = index % 5
            grid.addWidget(StatusBox(problem), row, column)

        if not team.problems:
            empty = QLabel("No problem files found.")
            empty.setStyleSheet("color: #6b7280;")
            layout.addWidget(empty)
        else:
            layout.addLayout(grid)


class PlatformPage(QWidget):
    def __init__(self, platform: PlatformResult) -> None:
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(12)

        if not platform.teams:
            empty = QLabel("No team directories found.")
            empty.setStyleSheet("color: #6b7280; font-size: 14px;")
            content_layout.addWidget(empty)
        else:
            for team in platform.teams:
                content_layout.addWidget(TeamPanel(team))

        content_layout.addStretch(1)
        scroll.setWidget(content)
        outer.addWidget(scroll)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.loader = RemoteResultLoader()
        self.worker_thread: QThread | None = None
        self.worker: LoaderWorker | None = None

        self.setWindowTitle("Check Server Dashboard")
        self.resize(1280, 860)
        self.setStyleSheet(
            """
            QMainWindow {
                background-color: #f3f4f6;
            }
            QTabWidget::pane {
                border: 1px solid #d4d8dd;
                background: #f9fafb;
                border-radius: 10px;
            }
            QTabBar::tab {
                background: #dbe4ea;
                color: #1f2937;
                padding: 10px 18px;
                margin-right: 4px;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
            }
            QTabBar::tab:selected {
                background: #ffffff;
                font-weight: 700;
            }
            QPushButton {
                background: #2563eb;
                color: white;
                padding: 10px 16px;
                border: none;
                border-radius: 8px;
                font-weight: 700;
            }
            QPushButton:disabled {
                background: #93c5fd;
            }
            """
        )

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("Vulnerability Status Dashboard")
        title.setStyleSheet("font-size: 24px; font-weight: 700; color: #111827;")

        self.status_label = QLabel("Idle")
        self.status_label.setStyleSheet("font-size: 13px; color: #4b5563;")

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh_data)

        header.addWidget(title)
        header.addStretch(1)
        header.addWidget(self.status_label)
        header.addWidget(self.refresh_button)
        layout.addLayout(header)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self.refresh_data()

    def refresh_data(self) -> None:
        self.refresh_button.setDisabled(True)
        self.status_label.setText("Loading remote results...")

        self.worker_thread = QThread()
        self.worker = LoaderWorker(self.loader)
        self.worker.moveToThread(self.worker_thread)
        self.worker_thread.started.connect(self.worker.run)
        self.worker.finished.connect(self._on_loaded)
        self.worker.failed.connect(self._on_failed)
        self.worker.finished.connect(self._cleanup_worker)
        self.worker.failed.connect(self._cleanup_worker)
        self.worker_thread.start()

    def _on_loaded(self, results: list[PlatformResult]) -> None:
        self.tabs.clear()
        for platform in results:
            self.tabs.addTab(PlatformPage(platform), platform.platform_name)

        self.status_label.setText("Load complete")
        self.refresh_button.setDisabled(False)

    def _on_failed(self, message: str) -> None:
        self.status_label.setText("Load failed")
        self.refresh_button.setDisabled(False)
        QMessageBox.critical(self, "Error", f"Failed to read remote data.\n\n{message}")

    def _cleanup_worker(self, *_args: object) -> None:
        if self.worker_thread is not None:
            self.worker_thread.quit()
            self.worker_thread.wait()
            self.worker_thread = None
        self.worker = None


def run_app() -> None:
    app = QApplication([])
    window = MainWindow()
    window.show()
    app.exec()
