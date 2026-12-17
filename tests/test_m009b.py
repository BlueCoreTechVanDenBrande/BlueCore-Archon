import os
import sys
import unittest
import tempfile

from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from PyQt6.QtWidgets import QApplication

from archon_database import ArchonDatabase

from archon_categories import (
    CategoryDatabase,
    CATEGORY_ROLE,
)

from BlueCore_Archon import ArchonWindow


class CategoryDefaultsTests(unittest.TestCase):

    def setUp(self):
        self.db = ArchonDatabase(":memory:")
        self.categories = CategoryDatabase(self.db)

    def tearDown(self):
        self.db.close()

    def test_new_category_collapsed(self):
        self.categories.create("Projects")

        self.assertEqual(
            self.categories.categories()[0]["collapsed"],
            1
        )

    def test_automatic_category_collapsed(self):
        self.db.create_profile("Network - Example")
        self.categories.sync_profiles()

        self.assertEqual(
            self.categories.categories()[0]["collapsed"],
            1
        )

    def test_existing_category_migration(self):
        category = self.categories.create("Projects")
        self.categories.set_collapsed(category, False)

        with self.db.connection:
            self.db.connection.execute("""
                DELETE FROM category_navigation_settings
                WHERE key='collapsed_defaults_v1'
            """)

        CategoryDatabase(self.db)

        self.assertEqual(
            self.categories.categories()[0]["collapsed"],
            1
        )

    def test_migration_only_runs_once(self):
        category = self.categories.create("Projects")
        self.categories.set_collapsed(category, False)

        CategoryDatabase(self.db)

        self.assertEqual(
            self.categories.categories()[0]["collapsed"],
            0
        )

    def test_expanded_state_survives_restart(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.db"

            db = ArchonDatabase(path)
            categories = CategoryDatabase(db)

            category = categories.create("Projects")
            categories.set_collapsed(category, False)

            db.close()

            db = ArchonDatabase(path)

            try:
                categories = CategoryDatabase(db)

                self.assertEqual(
                    categories.categories()[0]["collapsed"],
                    0
                )

            finally:
                db.close()


class CategoryNavigationTests(unittest.TestCase):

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

    def test_initial_category_collapsed(self):
        self.db.create_profile("Network - Example")
        self.window.refresh_profiles()

        self.assertEqual(
            self.window.profile_list.count(), 1
        )

        self.assertIsNone(
            self.window.selected_profile()
        )

    def test_expand_does_not_select_first_profile(self):
        self.db.create_profile("Network - Example")
        self.window.refresh_profiles()

        category = self.categories.categories()[0]["id"]

        self.controller.item_clicked(
            self.header(category)
        )

        self.assertEqual(
            self.window.profile_list.count(), 2
        )

        self.assertIsNone(
            self.window.selected_profile()
        )

    def test_expand_preserves_other_selection(self):
        first = self.db.create_profile("Backup - Example")
        self.db.create_profile("Network - Example")

        self.window.reveal_profile(first)

        category = next(
            row["id"]
            for row in self.categories.categories()
            if row["name"] == "Network"
        )

        self.controller.item_clicked(
            self.header(category)
        )

        self.assertEqual(
            self.window.selected_profile()[0],
            first
        )

    def test_collapse_selected_category(self):
        profile = self.db.create_profile(
            "Network - Example"
        )

        self.window.reveal_profile(profile)

        category = self.categories.category_for(profile)

        self.controller.item_clicked(
            self.header(category)
        )

        self.assertIsNone(
            self.window.selected_profile()
        )

        self.assertEqual(
            self.categories.categories()[0]["collapsed"],
            1
        )

    def test_collapse_does_not_select_other_profile(self):
        first = self.db.create_profile("Backup - Example")
        second = self.db.create_profile("Network - Example")

        self.window.reveal_profile(first)
        self.window.reveal_profile(second)

        category = self.categories.category_for(second)

        self.controller.item_clicked(
            self.header(category)
        )

        self.assertIsNone(
            self.window.selected_profile()
        )

    def test_reveal_still_expands_category(self):
        profile = self.db.create_profile(
            "Network - Example"
        )

        self.window.refresh_profiles()
        self.window.reveal_profile(profile)

        self.assertEqual(
            self.window.selected_profile()[0],
            profile
        )

    def test_search_does_not_change_saved_state(self):
        self.db.create_profile("Network - Example")
        self.window.refresh_profiles()

        self.window.search.setText("Example")

        self.assertEqual(
            self.categories.categories()[0]["collapsed"],
            1
        )

    def test_collapse_all_keeps_categories_collapsed(self):
        first = self.db.create_profile("Backup - Example")
        self.db.create_profile("Network - Example")

        self.window.reveal_profile(first)
        self.controller.set_all(True)

        self.assertTrue(
            all(
                row["collapsed"] == 1
                for row in self.categories.categories()
            )
        )

    def test_expand_all_does_not_select_first(self):
        self.db.create_profile("Backup - Example")
        self.db.create_profile("Network - Example")

        self.window.refresh_profiles()
        self.controller.set_all(False)

        self.assertIsNone(
            self.window.selected_profile()
        )

    def test_category_creation_preserves_selection(self):
        profile = self.db.create_profile("Network - Example")
        self.window.reveal_profile(profile)

        self.categories.create("Projects")

        self.window.refresh_profiles(
            preserve_scroll=True,
            expand_selected=False
        )

        self.assertEqual(
            self.window.selected_profile()[0],
            profile
        )

    def test_header_position_preserved(self):
        for number in range(30):
            self.categories.create(
                f"Category {number:02d}"
            )

        self.db.create_profile("Network - Example")
        self.window.refresh_profiles()

        category = next(
            row["id"]
            for row in self.categories.categories()
            if row["name"] == "Network"
        )

        self.window.show()
        self.app.processEvents()

        widget = self.window.profile_list

        widget.scrollToItem(
            self.header(category)
        )

        self.app.processEvents()

        before = widget.visualItemRect(
            self.header(category)
        ).top()

        self.controller.item_clicked(
            self.header(category)
        )

        self.app.processEvents()

        after = widget.visualItemRect(
            self.header(category)
        ).top()

        self.assertLessEqual(
            abs(after - before), 2
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
