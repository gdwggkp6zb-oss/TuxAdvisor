import copy
from contextlib import redirect_stdout,redirect_stderr
from datetime import date
import io
import json
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path

from tuxadvisor.catalog import (CatalogError, architecture, compact_list, end_date, entry_text, filter_entries, freshness_text, load_catalog,
                                support_state, support_text, validate)
from tuxadvisor.__main__ import main


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.data=load_catalog()
        self.by_id={e["id"]:e for e in self.data["entries"]}

    def test_compact_table_label(self):
        self.assertEqual(compact_list(["GNOME","KDE Plasma","Xfce"]),"GNOME, KDE Plasma +1")
        self.assertEqual(compact_list(["ARM64"]),"ARM64")
        self.assertEqual(compact_list([]),"")

    def test_seed_catalog_schema(self):
        self.assertEqual(len(self.data["entries"]),14)
        self.assertEqual(self.data["schema"],1)
        self.assertEqual(len(self.by_id),14)
        self.assertIs(validate(self.data),self.data)
        self.assertIn("bazzite",self.by_id)
        self.assertEqual(self.by_id["ubuntu-26.04"]["version"],"26.04 LTS")

    def test_x86_32bit_and_debian(self):
        ids={e["id"] for e in filter_entries(self.data,arch="i686")}
        self.assertEqual(ids,{"antix-26.1","opensuse-tumbleweed"})
        self.assertNotIn("debian-13",ids)
        self.assertNotIn("ubuntu-26.04",ids)

    def test_arm_filters_and_no_compatibility_promise(self):
        self.assertEqual(architecture("aarch64"),"ARM64")
        ids={e["id"] for e in filter_entries(self.data,arch="aarch64",desktop="GNOME")}
        self.assertIn("ubuntu-26.04",ids)
        self.assertIn("debian-13",ids)
        self.assertIn("fedora-45-workstation",ids)
        self.assertNotIn("bazzite",ids)
        self.assertEqual(filter_entries(self.data,arch="nonexistent"),[])
        self.assertIn("compatibilité matérielle garantie",entry_text(self.by_id["debian-13"],"fr"))

    def test_desktop_search_and_channel(self):
        ids=[e["id"] for e in filter_entries(self.data,"mint xfce",desktop="Xfce",channel="lts")]
        self.assertEqual(ids,["mint-27-xfce"])
        self.assertEqual([e["id"] for e in filter_entries(self.data,desktop="À configurer")],["arch"])
        self.assertEqual(filter_entries(self.data,"definitely-not-a-distro"),[])
        self.assertEqual(len(filter_entries(self.data)),14)

    def test_support_dates_inclusive_and_conditional_lts(self):
        self.assertEqual(end_date("2029-04"),date(2029,4,30))
        deb=self.by_id["debian-13"]
        self.assertEqual(support_state(deb,date(2028,8,9)),"published_standard")
        self.assertEqual(support_state(deb,date(2028,8,10)),"extended_check")
        self.assertEqual(support_state(deb,date(2030,7,1)),"past_date")
        self.assertEqual(support_state(self.by_id["arch"],date(2030,7,1)),"check_policy")
        self.assertIn("LTS conditionnel",support_text(deb,"fr",date(2026,12,26)))

    def test_freshness_and_translations(self):
        self.assertNotIn("actualiser",freshness_text(self.data,"fr",date(2027,1,1)))
        self.assertIn("needs review",freshness_text(self.data,"en",date(2027,7,1)))
        self.assertIn("Sources officielles",entry_text(self.by_id["bazzite"],"fr"))
        self.assertIn("Official sources",entry_text(self.by_id["bazzite"],"en"))
        self.assertIn("8 GB",entry_text(self.by_id["bazzite"],"en"))
        self.assertIn("Not recorded",entry_text(self.by_id["arch"],"en"))

    def test_missing_and_invalid_catalog(self):
        with TemporaryDirectory() as d:
            root=Path(d)/"missing.json"
            with self.assertRaises(CatalogError):
                load_catalog(root)
            root.write_text("{bad json",encoding="utf-8")
            with self.assertRaises(CatalogError):
                load_catalog(root)

    def test_invalid_fields(self):
        for key,bad in [("official_url","file:///tmp/evil"),("architectures",["i386"]),
                        ("channel",[]),("description",{"fr":"missing English"})]:
            with self.subTest(key=key):
                data=copy.deepcopy(self.data)
                data["entries"][0][key]=bad
                with self.assertRaises(CatalogError):
                    validate(data)
        data=copy.deepcopy(self.data)
        data["entries"].append(copy.deepcopy(data["entries"][0]))
        with self.assertRaises(CatalogError):
            validate(data)

    def test_unsupported_dates_and_unsourced_requirements(self):
        with self.assertRaises(CatalogError):end_date("2026-13")
        with self.assertRaises(CatalogError):end_date("20261226")
        data=copy.deepcopy(self.data)
        data["entries"][0]["requirements"][0]["source"]="https://example.invalid/"
        with self.assertRaises(CatalogError):validate(data)

    def test_catalog_cli_has_no_hardware_dependency(self):
        with patch("tuxadvisor.__main__.collect",side_effect=AssertionError("Must not scan")):
            stdout=io.StringIO()
            with redirect_stdout(stdout):
                self.assertEqual(main(["--catalog-json","--arch","x86","--lang","en"]),0)
            result=json.loads(stdout.getvalue())
            self.assertEqual({e["id"] for e in result["entries"]},{"antix-26.1","opensuse-tumbleweed"})
            stdout=io.StringIO()
            with redirect_stdout(stdout):
                self.assertEqual(main(["--catalog","--detail","bazzite"]),0)
            self.assertIn("Bazzite",stdout.getvalue())
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main(["--catalog","--detail","not-found"]),2)
