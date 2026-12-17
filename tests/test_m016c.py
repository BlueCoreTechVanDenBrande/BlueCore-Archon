import sqlite3
import unittest
from pathlib import Path

from archon_portability import (
    validate_category,
    validate_variable_config,
    export_category,
    import_category,
    export_variable_config,
)


class M016CPortabilityTests(unittest.TestCase):

    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute(
            "CREATE TABLE profiles (id INTEGER PRIMARY KEY)"
        )
        self.connection.executemany(
            "INSERT INTO profiles(id) VALUES (?)",
            [(1,), (2,), (3,)]
        )
        self.connection.commit()

    def tearDown(self):
        self.connection.close()

    def test_01_category_name(self):
        self.assertEqual(
            validate_category(" Custom "),
            "Custom"
        )

    def test_02_uncategorized(self):
        self.assertIsNone(validate_category(None))

    def test_03_invalid_category(self):
        for value in ("", " ", 123, [], {}, "Uncategorized"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_category(value)

    def test_04_category_length(self):
        with self.assertRaises(ValueError):
            validate_category("x" * 101)

    def test_05_category_control_characters(self):
        with self.assertRaises(ValueError):
            validate_category("bad\nname")

    def test_06_legacy_profile(self):
        self.assertEqual(
            export_category(self.connection, 1),
            {}
        )

    def test_07_category_roundtrip(self):
        import_category(self.connection, 1, "Custom")

        self.assertEqual(
            export_category(self.connection, 1),
            {"category": "Custom"}
        )

    def test_08_explicit_uncategorized(self):
        import_category(self.connection, 1, None)

        self.assertEqual(
            export_category(self.connection, 1),
            {"category": None}
        )

    def test_09_existing_category_reused(self):
        import_category(self.connection, 1, "Custom")
        import_category(self.connection, 2, "custom")

        count = self.connection.execute(
            "SELECT COUNT(*) FROM profile_categories"
        ).fetchone()[0]

        self.assertEqual(count, 1)

    def test_10_category_transaction_rollback(self):
        self.connection.execute("BEGIN")
        import_category(self.connection, 1, "Temporary")
        self.connection.rollback()

        self.assertEqual(
            export_category(self.connection, 1),
            {}
        )

    def test_11_missing_link(self):
        import_category(self.connection, 1, "Custom")

        self.assertEqual(
            export_category(self.connection, 2),
            {}
        )

    def test_12_legacy_variable_configuration(self):
        self.assertEqual(
            export_variable_config(
                {"command": 'printf "%s" "{value}"'}
            ),
            {}
        )

    def test_13_empty_configuration(self):
        self.assertEqual(
            validate_variable_config(
                'printf "%s" "{value}"',
                {}
            ),
            {}
        )

    def test_14_invalid_configuration(self):
        for value in (None, [], "invalid", 123):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_variable_config(
                        'printf "%s" "{value}"',
                        value
                    )

    def test_15_integer_configuration(self):
        config = validate_variable_config(
            'printf "%s" "{value}"',
            {"value": {"type": "Integer", "options": []}}
        )

        self.assertEqual(
            config["value"]["type"],
            "Integer"
        )

    def test_16_dropdown_configuration(self):
        config = validate_variable_config(
            'printf "%s" "{value}"',
            {
                "value": {
                    "type": "Dropdown",
                    "options": ["One", "Two"]
                }
            }
        )

        self.assertEqual(
            config["value"]["options"],
            ["One", "Two"]
        )

    def test_17_export_advanced_configuration(self):
        result = export_variable_config({
            "command": 'printf "%s" "{value}"',
            "variable_config":
                '{"value":{"type":"Integer","options":[]}}'
        })

        self.assertEqual(
            result["variable_config"]["value"]["type"],
            "Integer"
        )

    def test_18_empty_metadata_omitted(self):
        self.assertEqual(
            export_variable_config({
                "command": "pwd",
                "variable_config": "{}"
            }),
            {}
        )

    def test_19_schema_version_preserved(self):
        from archon_export import EXPORT_SCHEMA_VERSION

        self.assertEqual(EXPORT_SCHEMA_VERSION, 1)

    def test_20_application_version_preserved(self):
        from archon_export import EXPORT_APP_VERSION

        self.assertEqual(EXPORT_APP_VERSION, "1.1.0")


if __name__ == "__main__":
    unittest.main()
