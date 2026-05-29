from __future__ import annotations

from stat import S_ISREG
from stat import S_ISDIR

import paramiko

from config import DEFAULT_BASE_DIR, DEFAULT_HOST, DEFAULT_PASSWORD, DEFAULT_PORT, DEFAULT_USERNAME


class RemoteSSHClient:
    def __init__(
        self,
        host: str = DEFAULT_HOST,
        port: int = DEFAULT_PORT,
        username: str = DEFAULT_USERNAME,
        password: str = DEFAULT_PASSWORD,
    ) -> None:
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.client: paramiko.SSHClient | None = None
        self.sftp: paramiko.SFTPClient | None = None

    def connect(self) -> None:
        if self.client is not None:
            return

        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(
            hostname=self.host,
            port=self.port,
            username=self.username,
            password=self.password,
            timeout=10,
            banner_timeout=10,
            auth_timeout=10,
        )
        self.client = client
        self.sftp = client.open_sftp()

    def close(self) -> None:
        if self.sftp is not None:
            try:
                self.sftp.close()
            finally:
                self.sftp = None

        if self.client is not None:
            try:
                self.client.close()
            finally:
                self.client = None

    def test_connection(self) -> None:
        self.connect()

    def list_dirs(self, path: str) -> list[str]:
        if self.sftp is None:
            raise RuntimeError("SSH connection not established")

        directories: list[str] = []
        for entry in self.sftp.listdir_attr(path):
            if S_ISDIR(entry.st_mode):
                directories.append(entry.filename)

        return directories

    def list_files(self, path: str) -> list[str]:
        if self.sftp is None:
            raise RuntimeError("SSH connection not established")

        files: list[str] = []
        for entry in self.sftp.listdir_attr(path):
            if not S_ISDIR(entry.st_mode):
                files.append(entry.filename)

        return files

    def path_exists(self, path: str) -> bool:
        if self.sftp is None:
            raise RuntimeError("SSH connection not established")

        try:
            self.sftp.stat(path)
        except FileNotFoundError:
            return False

        return True

    def is_dir(self, path: str) -> bool:
        if self.sftp is None:
            raise RuntimeError("SSH connection not established")

        return S_ISDIR(self.sftp.stat(path).st_mode)

    def is_file(self, path: str) -> bool:
        if self.sftp is None:
            raise RuntimeError("SSH connection not established")

        return S_ISREG(self.sftp.stat(path).st_mode)

    def read_file(self, path: str) -> str:
        if self.sftp is None:
            raise RuntimeError("SSH connection not established")

        with self.sftp.open(path, "r") as remote_file:
            content = remote_file.read()

        if isinstance(content, bytes):
            return content.decode("utf-8", errors="ignore").strip()

        return str(content).strip()
