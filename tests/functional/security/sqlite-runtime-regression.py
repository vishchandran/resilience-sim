"""Functional qualification of the SQLite runtime dependency."""

import platform
import sqlite3
import tempfile
from pathlib import Path


def require(condition, message):
    """Fail explicitly, including when Python optimization is enabled."""
    if not condition:
        raise RuntimeError(message)


def passed(name):
    print(f"PASS: {name}", flush=True)


def main():
    require(platform.machine() == "aarch64", "Incorrect architecture")
    passed("Native ARM64 execution")

    print(f"SQLite runtime version: {sqlite3.sqlite_version}")

    with tempfile.TemporaryDirectory(prefix="sec004-") as directory:
        database = Path(directory) / "regression.db"

        connection = sqlite3.connect(database)

        try:
            connection.execute(
                "CREATE TABLE payments "
                "(id INTEGER PRIMARY KEY, amount INTEGER NOT NULL)"
            )
            connection.commit()
            passed("Database creation")

            connection.executemany(
                "INSERT INTO payments VALUES (?, ?)",
                [(1, 100), (2, 200), (3, 300)],
            )
            connection.commit()

            total = connection.execute(
                "SELECT SUM(amount) FROM payments"
            ).fetchone()[0]

            require(total == 600, "Incorrect committed total")
            passed("Insert, query and aggregation")

            connection.execute(
                "UPDATE payments SET amount = ? WHERE id = ?",
                (999, 1),
            )
            connection.rollback()

            amount = connection.execute(
                "SELECT amount FROM payments WHERE id = ?",
                (1,),
            ).fetchone()[0]

            require(amount == 100, "Rollback failed")
            passed("Transaction rollback")

            try:
                connection.execute(
                    "INSERT INTO payments VALUES (?, ?)",
                    (1, 400),
                )
            except sqlite3.IntegrityError:
                connection.rollback()
            else:
                raise RuntimeError("Duplicate key accepted")

            passed("Constraint enforcement")

            mode = connection.execute(
                "PRAGMA journal_mode=WAL"
            ).fetchone()[0]

            require(mode.lower() == "wal", "WAL unavailable")
            passed("Write-ahead logging")

            reader = sqlite3.connect(database)

            try:
                connection.execute(
                    "UPDATE payments SET amount = ? WHERE id = ?",
                    (150, 1),
                )

                amount = reader.execute(
                    "SELECT amount FROM payments WHERE id = ?",
                    (1,),
                ).fetchone()[0]

                require(
                    amount == 100,
                    "Uncommitted write visible to reader",
                )

                connection.commit()

                amount = reader.execute(
                    "SELECT amount FROM payments WHERE id = ?",
                    (1,),
                ).fetchone()[0]

                require(amount == 150, "Committed write unavailable")
                passed("Concurrent reader and transaction isolation")

            finally:
                reader.close()

            integrity = connection.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            require(integrity == "ok", "Database integrity failure")
            passed("Database integrity")

            connection.execute(
                "INSERT INTO payments VALUES (?, ?)",
                (4, 500),
            )

            # Close without committing the final transaction.

        finally:
            connection.close()

        recovered = sqlite3.connect(database)

        try:
            total, count = recovered.execute(
                "SELECT SUM(amount), COUNT(*) FROM payments"
            ).fetchone()

            require(total == 650, "Committed data not retained")
            require(count == 3, "Uncommitted data persisted")

            passed("Persistence after reopen")
            passed("Uncommitted transaction recovery")

        finally:
            recovered.close()

    print("PASS: SQLite runtime functional regression — 10/10")


if __name__ == "__main__":
    main()
