import os
import sys
import sqlite3
import unittest

from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtWidgets import QApplication

from archon_database import ArchonDatabase

from archon_categories import (
    CATEGORY_ROLE,
    ACTIVE_CATEGORY_BACKGROUND,
)

from BlueCore_Archon import ArchonWindow


class ActiveCategoryTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.db = ArchonDatabase(":memory:")
        self.window = ArchonWindow(self.db)
        self.controller = self.window.categories
        self.categories = self.controller.database

    def tearDown(self):
        self.window.close()

    def header(self, category_id):
        widget = self.window.profile_list

        for row in range(widget.count()):
            item = widget.item(row)

            if item.data(CATEGORY_ROLE) == category_id:
                return item

        self.fail("Category header not found.")

    def test_initial_active_category(self):
        self.assertIsNone(
            self.controller.active_category_id
        )

    def test_set_active_category(self):
        category = self.categories.create("Projects")

        self.controller.set_active_category(category)

        self.assertEqual(
            self.controller.active_category_id,
            category
        )

    def test_invalid_active_category(self):
        self.controller.set_active_category(9999)

        self.assertIsNone(
            self.controller.active_category_id
        )

    def test_clear_active_category(self):
        category = self.categories.create("Projects")

        self.controller.set_active_category(category)
        self.controller.clear_active_category()

        self.assertIsNone(
            self.controller.active_category_id
        )

    def test_new_profile_in_active_category(self):
        category = self.categories.create("Projects")

        self.controller.set_active_category(category)

        profile = self.controller.create_profile("Example")

        self.assertEqual(
            self.categories.category_for(profile),
            category
        )

    def test_new_profile_uncategorized(self):
        profile = self.controller.create_profile("Example")

        self.assertIsNone(
            self.categories.category_for(profile)
        )

    def test_explicit_category_overrides_prefix(self):
        category = self.categories.create("Projects")

        self.controller.set_active_category(category)

        profile = self.controller.create_profile(
            "Network - Example"
        )

        self.categories.sync_profiles()

        self.assertEqual(
            self.categories.category_for(profile),
            category
        )

    def test_explicit_uncategorized_preserved(self):
        profile = self.controller.create_profile(
            "Network - Example"
        )

        self.categories.sync_profiles()

        self.assertIsNone(
            self.categories.category_for(profile)
        )

    def test_invalid_name_rejected(self):
        with self.assertRaises(ValueError):
            self.controller.create_profile(" ")

        self.assertEqual(len(self.db.profiles()), 0)

    def test_duplicate_profile_rollback(self):
        category = self.categories.create("Projects")

        self.controller.set_active_category(category)
        self.controller.create_profile("Example")

        with self.assertRaises(sqlite3.IntegrityError):
            self.controller.create_profile("Example")

        self.assertEqual(len(self.db.profiles()), 1)

        self.assertEqual(
            len(self.categories.assignments()), 1
        )

    def test_category_click_activates(self):
        category = self.categories.create("Projects")

        self.window.refresh_profiles()

        self.controller.item_clicked(
            self.header(category)
        )

        self.assertEqual(
            self.controller.active_category_id,
            category
        )

    def test_active_category_highlight(self):
        category = self.categories.create("Projects")

        self.window.refresh_profiles()
        self.controller.set_active_category(category)

        self.assertEqual(
            self.header(category).background().color().name(),
            ACTIVE_CATEGORY_BACKGROUND
        )

    def test_profile_selection_activates_parent(self):
        category = self.categories.create("Projects")
        profile = self.db.create_profile("Example")

        self.categories.move(profile, category)
        self.window.reveal_profile(profile)

        self.assertEqual(
            self.controller.active_category_id,
            category
        )

    def test_uncategorized_selection_clears_active(self):
        category = self.categories.create("Projects")

        self.controller.set_active_category(category)

        profile = self.db.create_profile("Example")

        self.window.reveal_profile(profile)

        self.assertIsNone(
            self.controller.active_category_id
        )

    def test_new_category_automatically_active(self):
        with patch(
            "archon_categories.QInputDialog.getText",
            return_value=("Projects", True)
        ):
            self.controller.create_category()

        category = self.categories.categories()[0]["id"]

        self.assertEqual(
            self.controller.active_category_id,
            category
        )

    def test_create_profile_button_uses_category(self):
        category = self.categories.create("Projects")

        self.controller.set_active_category(category)

        with patch(
            "BlueCore_Archon.QInputDialog.getText",
            return_value=("Example", True)
        ):
            self.window.create_profile()

        profile = self.db.profiles()[0]["id"]

        self.assertEqual(
            self.categories.category_for(profile),
            category
        )

        self.assertEqual(
            self.window.selected_profile()[0],
            profile
        )

    def test_create_profile_cancelled(self):
        with patch(
            "BlueCore_Archon.QInputDialog.getText",
            return_value=("", False)
        ):
            self.window.create_profile()

        self.assertEqual(len(self.db.profiles()), 0)

    def test_new_category_remains_collapsed(self):
        with patch(
            "archon_categories.QInputDialog.getText",
            return_value=("Projects", True)
        ):
            self.controller.create_category()

        self.assertEqual(
            self.categories.categories()[0]["collapsed"],
            1
        )

    def test_deleted_active_category_fallback(self):
        category = self.categories.create("Projects")

        self.controller.set_active_category(category)
        self.categories.delete(category)

        profile = self.controller.create_profile("Example")

        self.assertIsNone(
            self.categories.category_for(profile)
        )

    def test_profile_button_tooltip(self):
        category = self.categories.create("Projects")

        self.controller.set_active_category(category)

        self.assertIn(
            "Projects",
            self.window.new_button.toolTip()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
