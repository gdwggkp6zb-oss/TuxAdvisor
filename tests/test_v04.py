import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from tuxadvisor import __version__
from tuxadvisor.detection import linux, windows
from tuxadvisor.export import payload, compare, save
from tuxadvisor.inventory import collect, UnsupportedSystem
from tuxadvisor.presentation import sections, report

class LinuxV04Tests(unittest.TestCase):
    def test_memory_separate(self):
        usable, available = linux.memory_info("MemTotal: 31983388 kB\nMemAvailable: 4800000 kB")
        self.assertEqual(usable, 31983388 * 1024)
        self.assertEqual(available, 4800000 * 1024)
        self.assertEqual(linux.memory_info("MemFree: 8 kB\n"), (None, None))

    def test_dmi_memory(self):
        def slot(n, size):
            return f"Handle 0x{n:04x}, DMI type 17, 40 bytes\nMemory Device\n\tSize: {size}\n\tSpeed: 4800 MT/s\n"
        self.assertEqual(linux.installed_memory(slot(1, "16 GB") + slot(2, "16 GB") + slot(3, "No Module Installed")), 32 << 30)
        self.assertIsNone(linux.installed_memory(slot(1, "16 GB") + slot(2, "Unknown")))
        self.assertIsNone(linux.installed_memory("Permission denied"))
        self.assertIsNone(linux.installed_memory(slot(1, "No Module Installed")))

    def test_desktop_not_distro(self):
        fields = linux.os_release('ID=ubuntu\nPRETTY_NAME="Ubuntu 26.04.1 LTS"\nVERSION_ID="26.04"')
        desktop, session = linux.desktop_info({"XDG_CURRENT_DESKTOP": "KDE", "KDE_SESSION_VERSION": "6", "XDG_SESSION_TYPE": "wayland"})
        self.assertEqual((desktop, session), ("KDE Plasma 6", "wayland"))
        with patch.object(linux, "command", return_value=""):
            self.assertIsNone(linux.variant_info(fields, desktop))
        with patch.object(linux, "command", return_value="install ok installed") as query:
            self.assertEqual(linux.variant_info(fields, desktop), "Kubuntu 26.04.1 LTS")
            query.assert_called_once_with("dpkg-query", "-W", "-f=${Status}", "kubuntu-desktop")
            self.assertIsNone(linux.variant_info(fields, "GNOME"))
        self.assertEqual(linux.desktop_info({}), (None, None))

    def test_os_release(self):
        self.assertEqual(linux.os_release('ID=debian\nPRETTY_NAME="Debian GNU/Linux 13"')["PRETTY_NAME"], "Debian GNU/Linux 13")
        self.assertNotIn("PRETTY_NAME", linux.os_release('PRETTY_NAME="unterminated'))

class IntegrationV04Tests(unittest.TestCase):
    def test_windows_memory_fields(self):
        data = windows.normalize(dict(cpu=[], gpu=[], disks=[], board=[], memory=[{"Capacity": 32<<30}],
                                      os=[{"Caption": "Windows 11 Pro"}], firmware="UEFI", ram_usable=31<<30, ram_available=20<<30))
        self.assertEqual((data["ram_installed"], data["ram_usable"], data["ram_available"]), (32<<30,31<<30,20<<30))
        self.assertEqual(data["distribution"], "Windows 11 Pro")

    def test_presentation_bilingual(self):
        data = {"native":"x86-64","distribution":"Ubuntu 26.04.1 LTS","variant":"Kubuntu 26.04.1 LTS",
                "desktop":"KDE Plasma 6","ram_installed":32<<30,"ram_usable":32750989312,"ram_available":12<<30,
                "gpu":["RTX 3080","AMD Radeon"],"disks":[("SSD",10**12)],"secure":0}
        self.assertEqual(len(sections(data,"fr")), 6)
        for label in ("RAM installée", "32.0 GiB", "30.5 GiB", "12.0 GiB", "Désactivé", "Kubuntu"):
            self.assertIn(label,report(data,"fr"))
        for label in ("Installed RAM", "Usable RAM", "Available RAM", "Disabled", "KDE Plasma 6"):
            self.assertIn(label,report(data,"en"))
        self.assertIn("0.0 GiB", report({"ram_available":0}, "en"))

    def test_json_v03_compatibility_and_txt(self):
        prev = {"schema":1,"version":"0.3.0","hardware":{"ram":32}}
        new = payload({"ram":32,"desktop":"KDE Plasma","ram_available":16}, "Linux", "x86-64")
        self.assertEqual(new["version"], __version__)
        self.assertEqual(compare(prev,new), {"ram_available":[None,16],"desktop":[None,"KDE Plasma"]})
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/"report.txt"
            save(p, {}, "Linux", "x86-64", "hello")
            self.assertIn("hello", p.read_text())
            with self.assertRaises(FileExistsError): save(p, {}, "Linux", "x86-64", "overwrite")

    def test_dispatch(self):
        with patch.object(linux,"collect",return_value={"native":"x86-64"}):
            self.assertEqual(collect("Linux"), {"native":"x86-64"})
        with self.assertRaises(UnsupportedSystem):
            collect("Darwin")

if __name__ == "__main__":
    unittest.main()
