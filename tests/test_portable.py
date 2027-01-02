import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from tuxadvisor.portable import system_env, portable_root, initial_directory


class PortableTests(unittest.TestCase):
    def test_native_tools_restore_original(self):
        env = {"LD_LIBRARY_PATH": "/bundle", "LD_LIBRARY_PATH_ORIG": "/native", "PATH": "/usr/bin"}
        self.assertEqual(system_env(env, frozen=True), {"LD_LIBRARY_PATH": "/native", "PATH": "/usr/bin"})
        self.assertEqual(system_env({"LD_LIBRARY_PATH": "/bundle"}, frozen=True), {})
        self.assertEqual(system_env(env, frozen=False), env)
        self.assertEqual(env["LD_LIBRARY_PATH"], "/bundle")

    def test_reports_and_iso_only_inside_portable_layout(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(sys, "frozen", True, create=True):
            root = Path(tmp)
            with patch.dict(os.environ, {"TUXADVISOR_PORTABLE_ROOT": str(root)}):
                self.assertIsNone(portable_root())
                (root/"Rapports").mkdir()
                (root/"ISO").mkdir()
                self.assertEqual(portable_root(), root.resolve())
                self.assertEqual(initial_directory("Rapports"), {"initialdir": str(root.resolve()/"Rapports")})
                self.assertEqual(initial_directory("ISO"), {"initialdir": str(root.resolve()/"ISO")})
                self.assertEqual(initial_directory("../"), {})
