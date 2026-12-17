import sqlite3
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
DATABASE_FILE = APP_DIR / "archon.db"


class ArchonDatabase:
    def __init__(self, path=DATABASE_FILE):
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.initialize()

    def initialize(self):
        with self.connection:
            self.connection.executescript("""
                CREATE TABLE IF NOT EXISTS profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS commands (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    command TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    working_directory TEXT DEFAULT '',
                    variable_config TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(profile_id)
                        REFERENCES profiles(id)
                        ON DELETE CASCADE
                );
            """)

        columns = {
            row["name"]
            for row in self.connection.execute(
                "PRAGMA table_info(commands)"
            )
        }

        if "variable_config" not in columns:
            with self.connection:
                self.connection.execute(
                    "ALTER TABLE commands ADD COLUMN "
                    "variable_config TEXT NOT NULL DEFAULT '{}'"
                )

    @staticmethod
    def validate_name(name):
        name = name.strip()

        if not name:
            raise ValueError("Profile name cannot be empty.")

        if len(name) > 100:
            raise ValueError("Maximum profile name length is 100.")

        return name

    def profiles(self, search=""):
        return self.connection.execute(
            """
            SELECT * FROM profiles
            WHERE instr(lower(name), lower(?)) > 0
            ORDER BY name COLLATE NOCASE
            """,
            (search,)
        ).fetchall()

    def create_profile(self, name):
        name = self.validate_name(name)

        with self.connection:
            cursor = self.connection.execute(
                "INSERT INTO profiles(name) VALUES (?)",
                (name,)
            )

        return cursor.lastrowid

    def rename_profile(self, profile_id, name):
        name = self.validate_name(name)

        with self.connection:
            cursor = self.connection.execute(
                "UPDATE profiles SET name=? WHERE id=?",
                (name, profile_id)
            )

            if cursor.rowcount != 1:
                raise ValueError("Profile not found.")

    def delete_profile(self, profile_id):
        with self.connection:
            self.connection.execute(
                "DELETE FROM profiles WHERE id=?",
                (profile_id,)
            )

    def duplicate_profile(self, profile_id, name):
        name = self.validate_name(name)

        with self.connection:
            source = self.connection.execute(
                "SELECT id FROM profiles WHERE id=?",
                (profile_id,)
            ).fetchone()

            if source is None:
                raise ValueError("Profile not found.")

            cursor = self.connection.execute(
                "INSERT INTO profiles(name) VALUES (?)",
                (name,)
            )

            new_id = cursor.lastrowid

            self.connection.execute(
                """
                INSERT INTO commands (
                    profile_id,
                    name,
                    command,
                    description,
                    working_directory,
                    variable_config
                )
                SELECT ?, name, command, description,
                       working_directory,
                       variable_config
                FROM commands
                WHERE profile_id=?
                """,
                (new_id, profile_id)
            )

        return new_id

    def commands(self, profile_id):
        return self.connection.execute(
            """
            SELECT * FROM commands
            WHERE profile_id=?
            ORDER BY name COLLATE NOCASE
            """,
            (profile_id,)
        ).fetchall()

    def get_command(self, command_id):
        return self.connection.execute(
            "SELECT * FROM commands WHERE id=?",
            (command_id,)
        ).fetchone()

    def create_command(self, profile_id, name, command,
                       description="", working_directory="",
                       variable_config=None):
        from archon_commands import validate_command

        name, command, working_directory = validate_command(
            name, command, working_directory
        )

        from archon_variable_config import (
            encode_configuration,
        )

        encoded = encode_configuration(
            command,
            variable_config or {}
        )

        with self.connection:
            cursor = self.connection.execute(
                """INSERT INTO commands
                (profile_id, name, command, description,
                 working_directory, variable_config)
                VALUES (?, ?, ?, ?, ?, ?)""",
                (profile_id, name, command,
                 description, working_directory, encoded)
            )

        return cursor.lastrowid

    def update_command(self, command_id, name, command,
                       description="", working_directory="",
                       variable_config=None):
        from archon_commands import validate_command

        name, command, working_directory = validate_command(
            name, command, working_directory
        )

        from archon_variable_config import (
            encode_configuration,
            configuration_from_record,
        )

        if variable_config is None:
            variable_config = configuration_from_record(
                self.get_command(command_id)
            )

        encoded = encode_configuration(
            command,
            variable_config
        )

        with self.connection:
            cursor = self.connection.execute(
                """UPDATE commands
                SET name=?, command=?, description=?,
                    working_directory=?, variable_config=?
                WHERE id=?""",
                (name, command, description,
                 working_directory, encoded, command_id)
            )

            if cursor.rowcount != 1:
                raise ValueError("Command not found.")

    def delete_command(self, command_id):
        with self.connection:
            self.connection.execute(
                "DELETE FROM commands WHERE id=?",
                (command_id,)
            )

    def close(self):
        self.connection.close()
