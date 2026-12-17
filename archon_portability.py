"""Optional profile metadata for schema version 1."""

import json

from archon_variable_config import encode_configuration


MAX_CATEGORY_LENGTH = 100


def validate_category(value):
    if value is None:
        return None

    if not isinstance(value, str):
        raise ValueError("Category must be text or null.")

    value = value.strip()

    if not value or len(value) > MAX_CATEGORY_LENGTH:
        raise ValueError("Invalid category length.")

    if any(ord(char) < 32 for char in value):
        raise ValueError("Invalid category characters.")

    if value.casefold() == "uncategorized":
        raise ValueError("Reserved category name.")

    return value


def validate_variable_config(command, value):
    if not isinstance(value, dict):
        raise ValueError(
            "Variable configuration must be an object."
        )

    return json.loads(
        encode_configuration(command, value)
    )


def export_category(connection, profile_id):
    tables = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table'"
        )
    }

    required = {
        "profile_categories",
        "profile_category_links",
    }

    if not required.issubset(tables):
        return {}

    row = connection.execute(
        """
        SELECT c.name
        FROM profile_category_links AS l
        LEFT JOIN profile_categories AS c
            ON c.id = l.category_id
        WHERE l.profile_id = ?
        """,
        (profile_id,)
    ).fetchone()

    if row is None:
        return {}

    return {"category": row[0]}


def import_category(connection, profile_id, category):
    category = validate_category(category)

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS profile_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE COLLATE NOCASE,
            collapsed INTEGER NOT NULL DEFAULT 1
                CHECK(collapsed IN (0, 1))
        )
        """
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS profile_category_links (
            profile_id INTEGER PRIMARY KEY
                REFERENCES profiles(id) ON DELETE CASCADE,
            category_id INTEGER
                REFERENCES profile_categories(id)
                ON DELETE SET NULL
        )
        """
    )

    category_id = None

    if category is not None:
        connection.execute(
            """
            INSERT OR IGNORE INTO profile_categories(name)
            VALUES (?)
            """,
            (category,)
        )

        row = connection.execute(
            """
            SELECT id FROM profile_categories
            WHERE name = ? COLLATE NOCASE
            """,
            (category,)
        ).fetchone()

        category_id = row[0]

    connection.execute(
        """
        INSERT INTO profile_category_links(
            profile_id, category_id
        )
        VALUES (?, ?)
        ON CONFLICT(profile_id) DO UPDATE SET
            category_id = excluded.category_id
        """,
        (profile_id, category_id)
    )


def export_variable_config(record):
    keys = record.keys()

    if "variable_config" not in keys:
        return {}

    raw = record["variable_config"]

    if not raw:
        return {}

    config = validate_variable_config(
        record["command"],
        json.loads(raw)
    )

    if not config:
        return {}

    return {"variable_config": config}
