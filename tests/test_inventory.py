import unittest
from unittest.mock import patch
from tuxadvisor.detection.windows import normalize
from tuxadvisor.__main__ import report


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.raw = dict(cpu=[{"Name": "Test CPU"}],
                        memory=[{"Capacity": str(16 << 30)}] * 2,
                        gpu=[{"Name": "Integrated"}, {"Name": "Dedicated"}],
                        disks=[{"Model": "SSD", "Size": "1000000000000"},
                               {"Model": "USB", "Size": None}],
                        board=[{"Manufacturer": "Example", "Product": "B1"}],
                        firmware="UEFI")

    def test_multiple_devices(self):
        output = report(normalize(self.raw), "fr")
        for value in ("32.0 GiB", "Integrated", "Dedicated", "1000.0 GB", "USB",
                      "Example B1", "UEFI", "Carte mère"):
            self.assertIn(value, output)

    def test_partial_memory(self):
        self.raw["memory"].append({"Capacity": None})
        self.assertIsNone(normalize(self.raw)["ram"])

    def test_missing_data(self):
        empty = dict.fromkeys(self.raw, [])
        empty["firmware"] = None
        self.assertGreaterEqual(report(normalize(empty), "en").count("Unknown"), 10)

    @patch("tuxadvisor.detection.linux.Path.glob", return_value=[])
    @patch("tuxadvisor.detection.linux.Path.is_dir", return_value=False)
    @patch("tuxadvisor.detection.linux.read", return_value="")
    def test_hidden_firmware(self, *_):
        from tuxadvisor.detection.linux import collect
        self.assertIsNone(collect()["firmware"])


if __name__ == "__main__":
    unittest.main()
