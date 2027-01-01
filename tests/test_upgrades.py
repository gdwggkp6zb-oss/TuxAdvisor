import unittest
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from unittest.mock import patch

from tuxadvisor.__main__ import main
from tuxadvisor.upgrades import assess, format_assessment, GIB


class UpgradeTests(unittest.TestCase):
    def codes(self, data, usage="general"):
        return {f["code"]: f for f in assess(data, usage)}

    def test_old_32bit_laptop(self):
        findings = self.codes({"native":"x86", "ram_usable":GIB, "cores":2,
                               "disks":[("Test · SATA · HDD", 160_000_000_000)]})
        self.assertIn("ram_low", findings)
        self.assertEqual(findings["ram_low"]["facts"]["target"], 8)
        self.assertIn("disk_hdd", findings)
        self.assertIn("cpu_few", findings)
        self.assertIn("arch_32", findings)

    def test_gaming_workstation_mixed_storage(self):
        findings = self.codes({"native":"x86-64","ram_usable":30.5*GIB,
                               "ram_installed":32*GIB,"cores":8,
                               "disks":[("Disk · SATA · HDD", 10), ("Disk · NVMe · SSD", 10)],
                               "gpu":["NVIDIA GeForce RTX 3080"]}, "gaming")
        self.assertIn("ram_target", findings)
        self.assertIn("disk_mixed", findings)
        self.assertNotIn("disk_hdd", findings)
        self.assertIn("gpu_gaming", findings)
        self.assertIn("gpu_nvidia", findings)
        self.assertNotIn("ram_low", findings)

    def test_useful_ram_not_free_ram(self):
        findings = self.codes({"ram_usable":16*GIB,"ram_available":0}, "gaming")
        self.assertIn("ram_target", findings)
        self.assertIn("ram_snapshot", findings)
        self.assertNotIn("ram_low", findings)

    def test_legacy_and_invalid_do_not_guess(self):
        for data in ({}, {"ram":64*GIB}, {"ram_usable":float("nan"), "ram_installed":-1},
                     {"ram_usable":True}):
            f = self.codes(data)
            self.assertIn("ram_unknown", f)
            self.assertNotIn("ram_low", f)

    def test_installed_is_labelled_separately(self):
        f = self.codes({"ram_installed":4*GIB})
        self.assertEqual(f["ram_low"]["facts"]["source"], "installed")
        self.assertIn("installés", format_assessment(list(f.values()), "fr"))

    def test_unknown_disk_not_assumed_from_bus(self):
        f = self.codes({"disks":[("Test · NVMe", 20), ("Test HDD", 30)]})
        self.assertIn("disk_unknown", f)
        self.assertNotIn("disk_ssd", f)
        self.assertNotIn("disk_hdd", f)
        self.assertIn("disk_free", f)

    def test_existing_ssd_with_unknown(self):
        f = self.codes({"disks":[("Test · SATA · SSD", 20), ("Unknown", 30)]})
        self.assertIn("disk_ssd", f)
        self.assertIn("disk_unknown", f)

    def test_arm_advice_no_replacement_guarantee(self):
        f = self.codes({"native":"ARM64", "ram_usable":8*GIB})
        self.assertIn("arch_arm", f)
        self.assertIn("replaceability", format_assessment(list(f.values()), "en"))

    def test_server_no_generic_ram_target(self):
        f = self.codes({"ram_usable":2*GIB}, "server")
        self.assertIn("ram_server", f)
        self.assertNotIn("ram_low", f)

    def test_all_profiles_format_both_languages(self):
        from tuxadvisor.recommend import USES
        for usage in USES:
            for lang in ("fr","en"):
                self.assertTrue(format_assessment(assess({"native":"x86","cores":2,
                    "ram_usable":2*GIB,"ram_available":0,"gpu":["NVIDIA"],
                    "disks":[("Test · SATA · HDD", 500)]}, usage), lang))

    def test_cli_delegates_to_single_local_scan(self):
        with patch("tuxadvisor.__main__.collect", return_value={"ram_usable":8*GIB}) as collect, redirect_stdout(StringIO()) as out:
            self.assertEqual(main(["--upgrades","--usage","gaming","--lang","en"]), 0)
            collect.assert_called_once()
            self.assertIn("16 GiB", out.getvalue())
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            main(["--usage","gaming"])

    def test_invalid_profile(self):
        with self.assertRaises(ValueError):
            assess({}, "unknown")
