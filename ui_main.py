from __future__ import annotations

import os
import traceback
from pathlib import Path

from PySide6.QtCore import QObject, QThread, QTimer, Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from config import (
    DEFAULT_BASE_DIR,
    DEFAULT_HOST,
    DEFAULT_PASSWORD,
    DEFAULT_PORT,
    PLATFORM_ORDER,
    DEFAULT_USERNAME,
    PLATFORM_DISPLAY_NAMES,
)
from data_loader import load_remote_results
from ssh_client import RemoteSSHClient

AUTO_REFRESH_INTERVAL_MS = 3000
SAFE_COLOR = "#cfeee0"
VULNERABLE_COLOR = "#ff1111"
ERROR_COLOR = "#d3d3d3"
COLUMN_COUNT = 5


class RefreshWorker(QObject):
    finished = Signal(dict)
    failed = Signal(str)

    def __init__(self, host: str, port: int, username: str, password: str, base_dir: str) -> None:
        super().__init__()
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.base_dir = base_dir

    def run(self) -> None:
        client = RemoteSSHClient(
            host=self.host,
            port=self.port,
            username=self.username,
            password=self.password,
        )
        try:
            client.connect()
            data = load_remote_results(client, self.base_dir)
        except Exception as exc:
            self.failed.emit(str(exc))
            return
        finally:
            try:
                client.close()
            except Exception:
                pass

        self.finished.emit(data)


class ConnectionWorker(QObject):
    succeeded = Signal()
    failed = Signal(str)

    def __init__(self, host: str, port: int, username: str, password: str) -> None:
        super().__init__()
        self.host = host
        self.port = port
        self.username = username
        self.password = password

    def run(self) -> None:
        client = RemoteSSHClient(
            host=self.host,
            port=self.port,
            username=self.username,
            password=self.password,
        )
        try:
            client.test_connection()
        except Exception as exc:
            self.failed.emit(str(exc))
            return
        finally:
            try:
                client.close()
            except Exception:
                pass

        self.succeeded.emit()


class StatusBox(QFrame):
    def __init__(self, label_text: str, raw_value: str) -> None:
        super().__init__()
        self.setObjectName("statusBox")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setLineWidth(1)
        self.setMinimumSize(100, 100)
        self.setMaximumWidth(100)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        normalized = str(raw_value).strip()
        if normalized == "0":
            background = SAFE_COLOR
            text = "0"
        elif normalized == "1":
            background = VULNERABLE_COLOR
            text = "1"
        else:
            background = ERROR_COLOR
            text = "?"

        self.setStyleSheet(
            f"""
            QFrame#statusBox {{
                background-color: {background};
                border: 2px solid #31497d;
            }}
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)

        title = QLabel(label_text)
        title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        title.setStyleSheet("font-size: 11px; font-weight: 700; color: #111827;")
        title.setWordWrap(True)
        layout.addWidget(title)

        value_label = QLabel(text)
        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        value_label.setStyleSheet("font-size: 20px; font-weight: 700; color: #111827;")
        layout.addStretch(1)
        layout.addWidget(value_label)
        layout.addStretch(1)


class TeamPanel(QWidget):
    def __init__(self, team_name: str, statuses: list[tuple[str, str]]) -> None:
        super().__init__()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        team_title = QLabel(team_name)
        team_title.setStyleSheet("font-size: 18px; font-weight: 700; color: #111827;")
        layout.addWidget(team_title)

        if not statuses:
            empty = QLabel("결과 없음")
            empty.setStyleSheet("color: #6b7280; font-size: 12px;")
            layout.addWidget(empty)
            return

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)

        for index, (label_text, raw_value) in enumerate(statuses):
            row = index // COLUMN_COUNT
            column = index % COLUMN_COUNT
            grid.addWidget(StatusBox(label_text, raw_value), row, column)

        layout.addLayout(grid)


class TeamOverviewPage(QWidget):
    def __init__(self, data: dict[str, dict[str, dict[str, str]]]) -> None:
        super().__init__()

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(8, 8, 8, 8)
        content_layout.setSpacing(18)

        team_map = _merge_platform_results_by_team(data)

        if not team_map:
            empty = QLabel("결과 없음")
            empty.setStyleSheet("color: #6b7280; font-size: 13px;")
            content_layout.addWidget(empty)
        else:
            for team_name in sorted(team_map, key=str.lower):
                content_layout.addWidget(TeamPanel(_format_team_name(team_name), team_map[team_name]))

        content_layout.addStretch(1)
        self.scroll_area.setWidget(content)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.scroll_area)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.connection_thread: QThread | None = None
        self.connection_worker: ConnectionWorker | None = None
        self.refresh_thread: QThread | None = None
        self.refresh_worker: RefreshWorker | None = None
        self.auto_refresh_enabled = False
        self.last_error_message: str | None = None

        self.auto_refresh_timer = QTimer(self)
        self.auto_refresh_timer.setInterval(AUTO_REFRESH_INTERVAL_MS)
        self.auto_refresh_timer.timeout.connect(self._refresh_if_idle)

        self.setWindowTitle("CheckServer")
        self.resize(1280, 800)
        self.setStyleSheet(
            """
            QMainWindow { background-color: #f8f8f8; }
            QLabel { color: #111827; }
            QLineEdit { padding: 8px; border: 1px solid #9ca3af; border-radius: 6px; background-color: #ffffff; }
            QPushButton { background-color: #2563eb; color: white; padding: 8px 14px; border-radius: 6px; font-weight: 700; }
            QPushButton:disabled { background-color: #93c5fd; }
            QTabWidget::pane { border: 1px solid #d1d5db; border-radius: 8px; background-color: #ffffff; }
            QTabBar::tab { background: #dbeafe; color: #1e3a8a; padding: 10px 12px; margin-right: 4px; border-top-left-radius: 8px; border-top-right-radius: 8px; }
            QTabBar::tab:selected { background: #ffffff; font-weight: 700; }
            """
        )

        central = QWidget()
        self.setCentralWidget(central)

        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(16, 16, 16, 16)
        root_layout.setSpacing(12)

        title = QLabel("CheckServer 결과 조회")
        title.setStyleSheet("font-size: 22px; font-weight: 700;")
        root_layout.addWidget(title)

        form = QVBoxLayout()
        form.setSpacing(10)

        connection_layout = QHBoxLayout()
        connection_layout.setSpacing(8)

        self.host_edit = QLineEdit(DEFAULT_HOST)
        self.host_edit.setPlaceholderText("IP")
        self.host_edit.setMinimumWidth(120)

        self.user_edit = QLineEdit(DEFAULT_USERNAME)
        self.user_edit.setPlaceholderText("ID")
        self.user_edit.setMinimumWidth(120)

        self.password_edit = QLineEdit(DEFAULT_PASSWORD)
        self.password_edit.setPlaceholderText("Password")
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_edit.setMinimumWidth(140)

        self.base_dir_edit = QLineEdit(DEFAULT_BASE_DIR)
        self.base_dir_edit.setPlaceholderText("Base Directory")
        self.base_dir_edit.setMinimumWidth(260)

        connection_layout.addWidget(QLabel("IP"))
        connection_layout.addWidget(self.host_edit)
        connection_layout.addWidget(QLabel("ID"))
        connection_layout.addWidget(self.user_edit)
        connection_layout.addWidget(QLabel("PW"))
        connection_layout.addWidget(self.password_edit)
        connection_layout.addWidget(QLabel("Base Dir"))
        connection_layout.addWidget(self.base_dir_edit)

        form.addLayout(connection_layout)

        buttons = QHBoxLayout()
        self.test_button = QPushButton("연결 테스트")
        self.test_button.clicked.connect(self.test_connection)

        self.refresh_button = QPushButton("새로고침")
        self.refresh_button.clicked.connect(self.refresh_results)

        self.status_label = QLabel("준비됨")
        self.status_label.setStyleSheet("font-size: 12px; color: #4b5563;")

        buttons.addWidget(self.test_button)
        buttons.addWidget(self.refresh_button)
        buttons.addStretch(1)
        buttons.addWidget(self.status_label)
        form.addLayout(buttons)

        root_layout.addLayout(form)

        self.content_container = QWidget()
        self.content_layout = QVBoxLayout(self.content_container)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.addWidget(TeamOverviewPage({}))
        root_layout.addWidget(self.content_container)

    def test_connection(self) -> None:
        self.auto_refresh_enabled = False
        self.auto_refresh_timer.stop()
        self._cleanup_connection_thread()
        self._set_busy("연결 테스트 중...")
        self.connection_thread = QThread()
        self.connection_worker = ConnectionWorker(
            host=self.host_edit.text().strip(),
            port=DEFAULT_PORT,
            username=self.user_edit.text().strip(),
            password=self.password_edit.text().strip(),
        )
        self.connection_worker.moveToThread(self.connection_thread)
        self.connection_thread.started.connect(self.connection_worker.run)
        self.connection_thread.finished.connect(self.connection_worker.deleteLater)
        self.connection_thread.finished.connect(self.connection_thread.deleteLater)
        self.connection_worker.succeeded.connect(self._on_connection_success)
        self.connection_worker.failed.connect(self._on_connection_failed)
        self.connection_worker.succeeded.connect(self._cleanup_connection_thread)
        self.connection_worker.failed.connect(self._cleanup_connection_thread)
        self.connection_thread.start()

    def refresh_results(self) -> None:
        if self.refresh_thread is not None and self.refresh_thread.isRunning():
            return

        self._set_busy("원격 결과를 불러오는 중...")
        self.refresh_thread = QThread()
        self.refresh_worker = RefreshWorker(
            host=self.host_edit.text().strip(),
            port=DEFAULT_PORT,
            username=self.user_edit.text().strip(),
            password=self.password_edit.text().strip(),
            base_dir=self.base_dir_edit.text().strip() or DEFAULT_BASE_DIR,
        )
        self.refresh_worker.moveToThread(self.refresh_thread)
        self.refresh_thread.started.connect(self.refresh_worker.run)
        self.refresh_thread.finished.connect(self.refresh_worker.deleteLater)
        self.refresh_thread.finished.connect(self.refresh_thread.deleteLater)
        self.refresh_worker.finished.connect(self._on_refresh_finished)
        self.refresh_worker.failed.connect(self._on_refresh_failed)
        self.refresh_worker.finished.connect(self._cleanup_refresh_thread)
        self.refresh_worker.failed.connect(self._cleanup_refresh_thread)
        self.refresh_thread.start()

    def _refresh_if_idle(self) -> None:
        if self.refresh_thread is not None and self.refresh_thread.isRunning():
            return
        if self.connection_thread is not None and self.connection_thread.isRunning():
            return
        self.refresh_results()

    def _on_connection_success(self) -> None:
        self.auto_refresh_enabled = True
        self.auto_refresh_timer.start()
        self.status_label.setText("연결 성공, 3초마다 자동 새로고침")
        self._set_idle()
        self.refresh_results()

    def _on_connection_failed(self, message: str) -> None:
        self.auto_refresh_enabled = False
        self.auto_refresh_timer.stop()
        QMessageBox.critical(self, "연결 실패", f"SSH 연결에 실패했습니다.\n\n{message}")
        self.status_label.setText("연결 실패")
        self._set_idle()

    def _on_refresh_finished(self, data: dict) -> None:
        scroll_state = self._capture_scroll_state()
        self._replace_content_page(TeamOverviewPage(data))
        self._restore_scroll_state(scroll_state)

        self.last_error_message = None
        if self.auto_refresh_enabled:
            self.status_label.setText("3초마다 자동 새로고침 중")
        else:
            self.status_label.setText("새로고침 완료")
        self._set_idle()

    def _on_refresh_failed(self, message: str) -> None:
        if message != self.last_error_message:
            QMessageBox.critical(self, "오류", f"원격 데이터를 읽는 중 오류가 발생했습니다.\n\n{message}")
            self.last_error_message = message

        if self.auto_refresh_enabled:
            self.status_label.setText("자동 새로고침 실패, 3초 후 다시 시도")
        else:
            self.status_label.setText("새로고침 실패")
        self._set_idle()

    def _cleanup_connection_thread(self) -> None:
        if self.connection_thread is not None:
            thread = self.connection_thread
            if thread.isRunning():
                thread.quit()
                thread.wait()
            self.connection_thread = None
            self.connection_worker = None

    def _cleanup_refresh_thread(self) -> None:
        if self.refresh_thread is not None:
            thread = self.refresh_thread
            if thread.isRunning():
                thread.quit()
                thread.wait()
            self.refresh_thread = None
            self.refresh_worker = None

    def closeEvent(self, event) -> None:
        self.auto_refresh_timer.stop()
        self._cleanup_connection_thread()
        self._cleanup_refresh_thread()
        super().closeEvent(event)

    def _set_busy(self, text: str) -> None:
        self.status_label.setText(text)
        self.test_button.setDisabled(True)
        self.refresh_button.setDisabled(True)

    def _set_idle(self) -> None:
        self.test_button.setDisabled(False)
        self.refresh_button.setDisabled(False)

    def _replace_content_page(self, page: QWidget) -> None:
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.content_layout.addWidget(page)

    def _capture_scroll_state(self) -> int:
        page = self._current_content_page()
        if isinstance(page, TeamOverviewPage):
            return page.scroll_area.verticalScrollBar().value()
        return 0

    def _restore_scroll_state(self, value: int) -> None:
        def apply_scroll() -> None:
            page = self._current_content_page()
            if isinstance(page, TeamOverviewPage):
                page.scroll_area.verticalScrollBar().setValue(value)

        QTimer.singleShot(0, apply_scroll)

    def _current_content_page(self) -> QWidget | None:
        if self.content_layout.count() == 0:
            return None
        item = self.content_layout.itemAt(0)
        if item is None:
            return None
        return item.widget()


def _configure_qt_environment() -> None:
    if os.name == "nt":
        windir = os.environ.get("WINDIR")
        if windir:
            font_dir = Path(windir) / "Fonts"
            if font_dir.exists():
                os.environ["QT_QPA_FONTDIR"] = str(font_dir)

    if "QT_QPA_PLATFORM" not in os.environ:
        os.environ["QT_QPA_PLATFORM"] = "windows"


def _problem_sort_key(name: str) -> tuple[int, int | str]:
    try:
        return (0, int(name))
    except ValueError:
        return (1, name)


def _format_team_name(team_name: str) -> str:
    normalized = team_name.strip()
    if normalized.endswith("-Team"):
        return normalized
    if normalized.endswith("팀"):
        return normalized
    if len(normalized) == 1 and normalized.isalpha():
        return f"{normalized.upper()}-Team"
    return normalized


def _display_platform_name(platform_name: str) -> str:
    return PLATFORM_DISPLAY_NAMES.get(platform_name, platform_name)


def _merge_platform_results_by_team(
    data: dict[str, dict[str, dict[str, str]]]
) -> dict[str, list[tuple[str, str]]]:
    order_map = {name: index for index, name in enumerate(PLATFORM_ORDER)}
    team_map: dict[str, list[tuple[str, str]]] = {}

    for platform_name, platform_data in sorted(
        data.items(),
        key=lambda item: (order_map.get(item[0], len(order_map)), item[0]),
    ):
        for team_name, problems in platform_data.items():
            statuses = team_map.setdefault(team_name, [])
            for problem_number in sorted(problems, key=_problem_sort_key):
                label = f"{_display_platform_name(platform_name)}_{problem_number}번"
                statuses.append((label, problems[problem_number]))

    return team_map


def run_app() -> None:
    _configure_qt_environment()
    app = QApplication([])
    app.setFont(QFont("Segoe UI"))
    print("CheckServer GUI 시작 중...", flush=True)
    window = MainWindow()
    window.show()
    print("메인 창 표시 완료", flush=True)
    try:
        exit_code = app.exec()
        print(f"GUI 종료 코드: {exit_code}", flush=True)
    except Exception:
        traceback.print_exc()
        raise


if __name__ == "__main__":
    run_app()
