import unittest
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication,
    QTabBar,
    QTabWidget,
)

from BlueCore_Archon import (
    OUTPUT_HEIGHT,
    STYLE,
    VERSION,
)

ROOT = Path(__file__).resolve().parents[1]


class M016APolishTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = (
            QApplication.instance()
            or QApplication([])
        )

    def test_01_version_preserved(self):
        self.assertEqual(VERSION, "1.1.0")

    def test_02_version_file_preserved(self):
        self.assertEqual(
            (ROOT / "VERSION").read_text().strip(),
            "1.1.0"
        )

    def test_03_output_height(self):
        self.assertEqual(OUTPUT_HEIGHT, 300)

    def test_04_disabled_primary_style(self):
        self.assertIn(
            "QPushButton#primary:disabled",
            STYLE
        )

    def test_05_disabled_background(self):
        section = STYLE.split(
            "QPushButton#primary:disabled", 1
        )[1].split("}", 1)[0]

        self.assertIn("#101721", section)

    def test_06_output_stretch(self):
        source = (
            ROOT / "BlueCore_Archon.py"
        ).read_text()

        self.assertIn(
            "vertical.setStretchFactor(1, 1)",
            source
        )

    def test_07_tab_close_button_api(self):
        from PyQt6.QtWidgets import QWidget

        tabs = QTabWidget()
        tabs.setTabsClosable(True)

        tabs.addTab(QWidget(), "Terminal 1")
        tabs.addTab(QWidget(), "Terminal 2")

        for side in (
            QTabBar.ButtonPosition.LeftSide,
            QTabBar.ButtonPosition.RightSide,
        ):
            tabs.tabBar().setTabButton(
                0, side, None
            )

            self.assertIsNone(
                tabs.tabBar().tabButton(0, side)
            )

        buttons = [
            tabs.tabBar().tabButton(1, side)
            for side in (
                QTabBar.ButtonPosition.LeftSide,
                QTabBar.ButtonPosition.RightSide,
            )
        ]

        self.assertTrue(
            any(button is not None for button in buttons)
        )

        tabs.close()

    def test_08_terminal_protection_preserved(self):
        source = (
            ROOT / "archon_terminal_tabs.py"
        ).read_text()

        self.assertIn(
            "if session.original:",
            source
        )

    def test_09_terminal_limit_preserved(self):
        from archon_terminal_tabs import MAX_TERMINALS

        self.assertEqual(MAX_TERMINALS, 8)

    def test_10_branding_preserved(self):
        source = (
            ROOT / "BlueCore_Archon.py"
        ).read_text()

        self.assertIn(
            "DEFINE. CONTROL. EXECUTE.",
            source
        )

        self.assertIn(
            "self.header_logo",
            source
        )


if __name__ == "__main__":
    unittest.main()
