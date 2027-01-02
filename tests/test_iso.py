import hashlib
import io
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from tuxadvisor import iso
from tuxadvisor.__main__ import main

SOURCE = iso.BY_ID["ubuntu-amd64"]
FILENAME = "ubuntu-26.04.1-desktop-amd64.iso"
PAYLOAD = b"synthetic ISO fixture" * 100
DIGEST = hashlib.sha256(PAYLOAD).hexdigest()


class Response(io.BytesIO):
    def __init__(self, data, length=None):
        super().__init__(data)
        self.headers = {} if length is None else {"Content-Length": str(length)}


def fake_opener(payload=PAYLOAD, checksum=DIGEST, length=len(PAYLOAD), name=FILENAME):
    def opener(source, filename):
        if filename == "SHA256SUMS":
            return Response(f"{checksum} *{name}\n".encode())
        assert filename == name
        return Response(payload, length)
    return opener


class ISOTests(unittest.TestCase):
    def test_curated_source_matches_catalog(self):
        from tuxadvisor.catalog import load_catalog
        entries = {e["id"]: e for e in load_catalog()["entries"]}
        for source in iso.SOURCES:
            name = source.id.split("-")[0]
            key = "debian-13" if name == "debian" else name + "-26.04"
            self.assertIn(source.arch, entries[key]["architectures"])
            self.assertTrue(source.directory.startswith("https://"))

    def test_manifest_strict_names_and_numeric_version(self):
        rows = [f"{DIGEST} *ubuntu-26.04.{n}-desktop-amd64.iso" for n in (1, 2, 10)]
        rows += [f"{DIGEST} *../{FILENAME}", f"{DIGEST} *ubuntu-26.04.1-desktop-arm64.iso",
                 f"{DIGEST} *./{FILENAME}", f"{DIGEST} *ubuntu-26.10-desktop-amd64.iso"]
        entries = iso.parse_manifest(SOURCE, "\n".join(rows).encode())
        self.assertEqual(len(entries), 3)
        self.assertEqual(max(entries, key=iso.version_key), "ubuntu-26.04.10-desktop-amd64.iso")

    def test_manifest_duplicate_conflict(self):
        raw = f"{DIGEST} *{FILENAME}\n{'0'*64}  {FILENAME}\n".encode()
        with self.assertRaisesRegex(iso.ISOError, "manifest_invalid"):
            iso.parse_manifest(SOURCE, raw)

    def test_manifest_missing_and_large(self):
        for raw, code in ((b"not a manifest", "no_image"), (b"x"*(iso.MAX_MANIFEST+1), "manifest_large")):
            with self.assertRaisesRegex(iso.ISOError, code):
                iso.parse_manifest(SOURCE, raw)

    def test_manifest_fetch_limit(self):
        with self.assertRaisesRegex(iso.ISOError, "manifest_large"):
            iso.manifest(SOURCE, opener=lambda *a: Response(b"x"*(iso.MAX_MANIFEST+1)))

    def test_url_restrictions(self):
        iso.ensure_url(SOURCE, SOURCE.directory+FILENAME, FILENAME)
        for url in ("http://releases.ubuntu.com/26.04/"+FILENAME,
                    "https://evil.example/26.04/"+FILENAME,
                    "https://releases.ubuntu.com.evil.example/26.04/"+FILENAME,
                    "https://releases.ubuntu.com/26.04/../"+FILENAME,
                    "https://user@releases.ubuntu.com/26.04/"+FILENAME,
                    SOURCE.directory+FILENAME+"?redirect=evil",
                    SOURCE.directory+"other.iso"):
            with self.subTest(url=url), self.assertRaisesRegex(iso.ISOError, "unsafe_url"):
                iso.ensure_url(SOURCE, url, FILENAME)

    def test_debian_redirect_and_version(self):
        s = iso.BY_ID["debian-arm64"]
        name = "debian-13.2.0-arm64-netinst.iso"
        iso.ensure_url(s, "https://cdimage.debian.org/debian-cd/13.2.0/arm64/iso-cd/"+name, name)
        self.assertFalse(s.matches("debian-14.0.0-arm64-netinst.iso"))
        with self.assertRaises(iso.ISOError):
            iso.ensure_url(s, "https://cdimage.debian.org/debian-cd/13.2.0/amd64/iso-cd/"+name, name)

    def test_download_progress_and_verify(self):
        with tempfile.TemporaryDirectory() as tmp:
            events = []
            result = iso.download(SOURCE, tmp, opener=fake_opener(), progress=events.append)
            self.assertEqual(result.path.read_bytes(), PAYLOAD)
            self.assertEqual(result.sha256, DIGEST)
            self.assertEqual([p.resolve() for p in Path(tmp).iterdir()], [result.path.resolve()])
            self.assertIn("verify", [x.phase for x in events])
            self.assertEqual(iso.verify(SOURCE, result.path, opener=fake_opener()).sha256, DIGEST)

    def test_no_overwrite_even_symlink_or_race(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/FILENAME
            path.write_bytes(b"keep")
            with self.assertRaisesRegex(iso.ISOError, "exists"):
                iso.download(SOURCE, tmp, opener=fake_opener())
            self.assertEqual(path.read_bytes(), b"keep")
            path.unlink()
            def race(temp, target):
                target.write_bytes(b"other file")
                raise FileExistsError
            with patch.object(iso, "publish", side_effect=race):
                with self.assertRaisesRegex(iso.ISOError, "exists"):
                    iso.download(SOURCE, tmp, opener=fake_opener())
            self.assertEqual(path.read_bytes(), b"other file")
            self.assertEqual(len(list(Path(tmp).iterdir())), 1)

    def test_checksum_length_and_cancellation_cleanup(self):
        cases = ((fake_opener(checksum="0"*64), "checksum"),
                 (fake_opener(length=len(PAYLOAD)+1), "size_invalid"),
                 (fake_opener(length=len(PAYLOAD)-1), "size_invalid"))
        for opener, code in cases:
            with tempfile.TemporaryDirectory() as tmp:
                with self.assertRaisesRegex(iso.ISOError, code):
                    iso.download(SOURCE, tmp, opener=opener)
                self.assertEqual(list(Path(tmp).iterdir()), [])
        with tempfile.TemporaryDirectory() as tmp:
            cancel = threading.Event()
            def progress(event):
                if event.phase == "transfer":
                    cancel.set()
            with self.assertRaisesRegex(iso.ISOError, "cancelled"):
                iso.download(SOURCE, tmp, cancel=cancel, progress=progress, opener=fake_opener())
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_unknown_size_and_disk_full(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = iso.download(SOURCE, tmp, opener=fake_opener(length=None))
            self.assertEqual(result.size, len(PAYLOAD))
            result.path.unlink()
            with patch.object(iso.shutil, "disk_usage", return_value=type("Usage", (), {"free":0})()):
                with self.assertRaisesRegex(iso.ISOError, "space"):
                    iso.download(SOURCE, tmp, opener=fake_opener())
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_local_verify_failure_never_changes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/FILENAME
            path.write_bytes(b"bad")
            with self.assertRaisesRegex(iso.ISOError, "checksum"):
                iso.verify(SOURCE, path, opener=fake_opener())
            self.assertEqual(path.read_bytes(), b"bad")

    def test_io_error_cleans_partial(self):
        class Broken(Response):
            def read(self, size=-1):
                raise OSError("network")
        def opener(s, filename):
            return fake_opener()(s, filename) if filename == "SHA256SUMS" else Broken(PAYLOAD, len(PAYLOAD))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(OSError):
                iso.download(SOURCE, tmp, opener=opener)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_cli_offline_list_and_explicit_download(self):
        with patch("tuxadvisor.__main__.collect", side_effect=AssertionError("unexpected scan")):
            with patch("sys.stdout", new_callable=io.StringIO) as stdout:
                self.assertEqual(main(["--iso-list"]), 0)
                self.assertIn("debian-arm64", stdout.getvalue())
            with patch("tuxadvisor.__main__.iso.download", return_value=iso.Result(Path(FILENAME), DIGEST, 10)) as download:
                with patch("sys.stdout", new_callable=io.StringIO), patch("sys.stderr", new_callable=io.StringIO):
                    self.assertEqual(main(["--iso-download", SOURCE.id, "--destination", "."]), 0)
                download.assert_called_once()
