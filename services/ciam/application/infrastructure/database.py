from pathlib import Path

import psycopg
from psycopg.rows import dict_row


class Database:
    def __init__(
        self,
        host: str,
        database: str,
        username: str,
        password_file: str,
        port: int = 5432,
    ):
        self._settings = {
            "host": host,
            "port": port,
            "dbname": database,
            "user": username,
            "password": Path(password_file).read_text().strip(),
            "connect_timeout": 3,
            "row_factory": dict_row,
            "options": (
                "-c statement_timeout=5000 "
                "-c lock_timeout=3000 "
                "-c search_path=public"
            ),
        }

    def connect(self):
        return psycopg.connect(**self._settings)

    def ready(self) -> bool:
        try:
            with self.connect() as connection:
                connection.execute("SELECT 1").fetchone()
            return True
        except psycopg.Error:
            return False
