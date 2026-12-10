import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "instance" / "vehicles.db"


def get_db_connection(db_path=DATABASE_PATH):
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(db_path=DATABASE_PATH):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    connection = get_db_connection(db_path)

    try:
        schema = (BASE_DIR / "schema.sql").read_text(
            encoding="utf-8"
        )
        connection.executescript(schema)
        connection.commit()
    finally:
        connection.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")