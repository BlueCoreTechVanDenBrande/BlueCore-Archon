import os
import sys
import sqlite3
import tempfile
import unittest

from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from archon_database import ArchonDatabase
from archon_categories import (
    CategoryDatabase,
    CATEGORY_ROLE,
)
from BlueCore_Archon import ArchonWindow


class CategoryDatabaseTests(unittest.TestCase):

    def setUp(self):
        self.db = ArchonDatabase(":memory:")
        self.categories = CategoryDatabase(self.db)

    def tearDown(self):
        self.db.close()

    def test_empty_categories(self):
        self.assertEqual(
            len(self.categories.categories()), 0
        )

    def test_create_category(self):
        self.assertGreater(
            self.categories.create("Projects"), 0
        )

    def test_trim_name(self):
        self.categories.create(" Projects ")

        self.assertEqual(
            self.categories.categories()[0]["name"],
            "Projects"
        )

    def test_empty_name(self):
        with self.assertRaises(ValueError):
            self.categories.create(" ")

    def test_reserved_name(self):
        with self.assertRaises(ValueError):
            self.categories.create("uncategorized")

    def test_long_name(self):
        with self.assertRaises(ValueError):
            self.categories.create("X" * 101)

    def test_duplicate_category(self):
        self.categories.create("Projects")

        with self.assertRaises(sqlite3.IntegrityError):
            self.categories.create("projects")

    def test_rename_category(self):
        category = self.categories.create("Old")
        self.categories.rename(category, "New")

        self.assertEqual(
            self.categories.categories()[0]["name"],
            "New"
        )

    def test_missing_category_rename(self):
        with self.assertRaises(ValueError):
            self.categories.rename(999, "Missing")

    def test_move_profile(self):
        profile = self.db.create_profile("Example")
        category = self.categories.create("Projects")

        self.categories.move(profile, category)

        self.assertEqual(
            self.categories.category_for(profile),
            category
        )

    def test_move_to_uncategorized(self):
        profile = self.db.create_profile("Example")
        category = self.categories.create("Projects")

        self.categories.move(profile, category)
        self.categories.move(profile, None)

        self.assertIsNone(
            self.categories.category_for(profile)
        )

    def test_delete_preserves_profile(self):
        profile = self.db.create_profile("Example")
        category = self.categories.create("Projects")

        self.categories.move(profile, category)
        self.categories.delete(category)

        self.assertEqual(
            self.db.profiles()[0]["id"],
            profile
        )

        self.assertIsNone(
            self.categories.category_for(profile)
        )

    def test_delete_preserves_commands(self):
        profile = self.db.create_profile("Example")
        category = self.categories.create("Projects")

        command = self.db.create_command(
            profile, "Version", "uname -a"
        )

        self.categories.move(profile, category)
        self.categories.delete(category)

        self.assertEqual(
            self.db.get_command(command)["profile_id"],
            profile
        )

    def test_profile_delete_cascade(self):
        profile = self.db.create_profile("Example")
        category = self.categories.create("Projects")

        self.categories.move(profile, category)
        self.db.delete_profile(profile)

        self.assertNotIn(
            profile,
            self.categories.assignments()
        )

    def test_automatic_category(self):
        profile = self.db.create_profile(
            "Kali - Example"
        )

        self.categories.sync_profiles()

        self.assertIsNotNone(
            self.categories.category_for(profile)
        )

    def test_automatic_category_case(self):
        self.assertEqual(
            self.categories.detect_category(
                "network - Example"
            ),
            "Network"
        )

    def test_unknown_prefix(self):
        self.assertIsNone(
            self.categories.detect_category(
                "Unknown - Example"
            )
        )

    def test_ordinary_profile(self):
        profile = self.db.create_profile("System")
        self.categories.sync_profiles()

        self.assertIsNone(
            self.categories.category_for(profile)
        )

    def test_manual_override_preserved(self):
        profile = self.db.create_profile(
            "Kali - Example"
        )

        self.categories.sync_profiles()
        self.categories.move(profile, None)
        self.categories.sync_profiles()

        self.assertIsNone(
            self.categories.category_for(profile)
        )

    def test_deleted_category_not_recreated(self):
        profile = self.db.create_profile(
            "Kali - Example"
        )

        self.categories.sync_profiles()

        self.categories.delete(
            self.categories.category_for(profile)
        )

        self.categories.sync_profiles()

        self.assertEqual(
            len(self.categories.categories()), 0
        )

    def test_collapsed_state(self):
        category = self.categories.create("Projects")

        self.categories.set_collapsed(category, True)

        self.assertEqual(
            self.categories.categories()[0]["collapsed"],
            1
        )

    def test_expanded_state(self):
        category = self.categories.create("Projects")

        self.categories.set_collapsed(category, True)
        self.categories.set_collapsed(category, False)

        self.assertEqual(
            self.categories.categories()[0]["collapsed"],
            0
        )

    def test_invalid_profile_reference(self):
        category = self.categories.create("Projects")

        with self.assertRaises(sqlite3.IntegrityError):
            self.categories.move(9999, category)

    def test_invalid_category_reference(self):
        profile = self.db.create_profile("Example")

        with self.assertRaises(sqlite3.IntegrityError):
            self.categories.move(profile, 9999)

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.db"

            db = ArchonDatabase(path)
            categories = CategoryDatabase(db)

            profile = db.create_profile("Example")
            category = categories.create("Projects")

            categories.move(profile, category)
            categories.set_collapsed(category, True)

            db.close()

            db = ArchonDatabase(path)
            categories = CategoryDatabase(db)

            try:
                self.assertEqual(
                    categories.category_for(profile),
                    category
                )

                self.assertEqual(
                    categories.categories()[0]["collapsed"],
                    1
                )

            finally:
                db.close()


class CategoryInterfaceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.db = ArchonDatabase(":memory:")
        self.window = ArchonWindow(self.db)
        self.categories = self.window.categories

    def tearDown(self):
        self.window.close()

    def add_profile(self):
        profile = self.db.create_profile(
            "Kali - Example"
        )

        self.window.refresh_profiles(profile)

        return profile

    def test_category_button(self):
        self.assertEqual(
            self.categories.button.text(),
            "Categories"
        )

    def test_ordinary_list_unchanged(self):
        self.db.create_profile("Example")
        self.window.refresh_profiles()

        self.assertEqual(
            self.window.profile_list.count(), 1
        )

    def test_header_and_profile(self):
        self.add_profile()

        self.assertEqual(
            self.window.profile_list.count(), 2
        )

    def test_header_has_no_profile_id(self):
        self.add_profile()

        header = self.window.profile_list.item(0)

        self.assertIsNone(
            header.data(Qt.ItemDataRole.UserRole)
        )

        self.assertIsNotNone(
            header.data(CATEGORY_ROLE)
        )

    def test_selected_profile_preserved(self):
        profile = self.add_profile()

        self.assertEqual(
            self.window.selected_profile()[0],
            profile
        )

    def test_collapse_category(self):
        self.add_profile()

        self.categories.set_all(True)

        self.assertEqual(
            self.window.profile_list.count(), 1
        )

        self.assertIsNone(
            self.window.selected_profile()
        )

    def test_expand_category(self):
        self.add_profile()

        self.categories.set_all(True)
        self.categories.set_all(False)

        self.assertEqual(
            self.window.profile_list.count(), 2
        )

    def test_search_collapsed_category(self):
        profile = self.add_profile()

        self.categories.set_all(True)
        self.window.search.setText("Example")

        self.assertEqual(
            self.window.selected_profile()[0],
            profile
        )

    def test_reveal_collapsed_profile(self):
        profile = self.add_profile()

        self.categories.set_all(True)
        self.window.reveal_profile(profile)

        self.assertEqual(
            self.window.selected_profile()[0],
            profile
        )

    def test_empty_category_visible(self):
        self.categories.database.create("Projects")
        self.window.refresh_profiles()

        self.assertEqual(
            self.window.profile_list.count(), 1
        )

        self.assertIsNone(
            self.window.selected_profile()
        )

    def test_category_header_not_selectable(self):
        self.add_profile()

        header = self.window.profile_list.item(0)

        self.assertFalse(
            bool(
                header.flags()
                & Qt.ItemFlag.ItemIsSelectable
            )
        )

    def test_click_collapse(self):
        self.add_profile()

        header = self.window.profile_list.item(0)
        self.categories.item_clicked(header)

        self.assertEqual(
            self.window.profile_list.count(), 1
        )

    def test_click_expand(self):
        self.add_profile()
        self.categories.set_all(True)

        header = self.window.profile_list.item(0)
        self.categories.item_clicked(header)

        self.assertEqual(
            self.window.profile_list.count(), 2
        )

    def test_search_no_match(self):
        self.add_profile()
        self.window.search.setText("Missing")

        self.assertEqual(
            self.window.profile_list.count(), 0
        )

    def test_workspace_name_unchanged(self):
        self.add_profile()

        self.assertEqual(
            self.window.workspace_heading.text(),
            "Kali - Example"
        )

    def test_move_preserves_selection(self):
        profile = self.add_profile()

        category = self.categories.database.create(
            "Projects"
        )

        self.categories.database.move(
            profile, category
        )

        self.window.reveal_profile(profile)

        self.assertEqual(
            self.window.selected_profile()[0],
            profile
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
