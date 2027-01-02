import unittest
from tuxadvisor.gui_layout import row_height


class RowHeightTests(unittest.TestCase):
    def test_normal_font(self):
        self.assertGreaterEqual(row_height(14, 15), 22)

    def test_large_font(self):
        for regular, bold in [(18, 19), (25, 28), (32, 34), (48, 50)]:
            with self.subTest(regular=regular, bold=bold):
                self.assertGreaterEqual(row_height(regular, bold), max(regular, bold) + 6)

    def test_bold_font_not_clipped(self):
        self.assertGreater(row_height(14, 28), row_height(14, 14))
