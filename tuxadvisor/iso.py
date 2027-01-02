"""Opt-in ISO transfers from curated official HTTPS repositories.

Checksums verify integrity against the HTTPS manifest, not OpenPGP authenticity.
No installation, device access, arbitrary URL fetching or overwrite.
"""
from dataclasses import dataclass
import hashlib
import hmac
import os
from pathlib import Path
import re
import shutil
import tempfile
import time
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

CHUNK = 1024 * 1024
MAX_MANIFEST = 1024 * 1024
TIMEOUT = 15
MAX_ISO = 20 * 1024 ** 3


class ISOError(Exception):
    """Stable bilingual error code."""
    def __init__(self, code):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Source:
    id: str
    name: str
    arch: str
    directory: str
    pattern: str

    def matches(self, filename):
        return re.fullmatch(self.pattern, filename, re.ASCII) is not None


def ubuntu(flavour, arch, directory):
    suffix = "amd64" if arch == "x86-64" else "arm64"
    return Source(f"{flavour}-{suffix}", f"{flavour.capitalize()} 26.04 LTS", arch,
                  directory, rf"{flavour}-26\.04(?:\.\d+)?-desktop-{suffix}\.iso")


SOURCES = (
    ubuntu("ubuntu", "x86-64", "https://releases.ubuntu.com/26.04/"),
    ubuntu("ubuntu", "ARM64", "https://cdimage.ubuntu.com/releases/26.04/release/"),
    *(ubuntu(f, "x86-64", f"https://cdimage.ubuntu.com/{f}/releases/26.04/release/")
      for f in ("kubuntu", "xubuntu", "lubuntu")),
    *(Source(f"debian-{a}", "Debian 13 netinst", arch,
              f"https://cdimage.debian.org/debian-cd/current/{a}/iso-cd/",
              rf"debian-13\.\d+\.\d+-{a}-netinst\.iso")
      for a, arch in (("amd64", "x86-64"), ("arm64", "ARM64"))),
)
BY_ID = {s.id: s for s in SOURCES}


def ensure_url(source, url, filename):
    """Allow only the selected project's HTTPS directory and file.
    
    Official Ubuntu CDN aliases and Debian current -> versioned redirects are
    permitted explicitly. Cross-project redirects fail closed.
    """
    base = urlsplit(source.directory)
    target = urlsplit(url)
    if (target.scheme != "https" or target.username or target.password or
            target.port not in (None, 443) or target.query or target.fragment or
            not target.hostname or "%" in target.path or "\\" in target.path):
        raise ISOError("unsafe_url")
    host = target.hostname
    if base.hostname == "cdimage.ubuntu.com":
        allowed_hosts = {"cdimage.ubuntu.com", "web.cdimage.ubuntu.com",
                         "download.cdimage.ubuntu.com", "www.cdimage.ubuntu.com"}
        allowed_paths = {base.path + filename}
        if source.id == "ubuntu-arm64":
            allowed_paths.add("/ubuntu" + base.path + filename)
        ok = host in allowed_hosts and target.path in allowed_paths
    elif base.hostname == "releases.ubuntu.com":
        ok = host in {"releases.ubuntu.com", "www.releases.ubuntu.com"} and target.path == base.path + filename
    elif base.hostname == "cdimage.debian.org":
        path = re.escape(base.path).replace("current", r"(?:current|13\.\d+\.\d+)")
        ok = host == base.hostname and re.fullmatch(path + re.escape(filename), target.path)
    else:
        ok = False
    if not ok:
        raise ISOError("unsafe_url")


class SafeRedirect(HTTPRedirectHandler):
    def __init__(self, source, filename):
        self.source, self.filename = source, filename

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        ensure_url(self.source, newurl, self.filename)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def open_official(source, filename):
    if filename != "SHA256SUMS" and not source.matches(filename):
        raise ISOError("invalid_name")
    url = source.directory + filename
    ensure_url(source, url, filename)
    opener = build_opener(SafeRedirect(source, filename))
    response = opener.open(Request(url, headers={"User-Agent": "TuxAdvisor/0.8",
                                                  "Accept-Encoding": "identity"}), timeout=TIMEOUT)
    try:
        ensure_url(source, response.geturl(), filename)
        if response.status != 200 or response.headers.get("Content-Encoding", "identity").lower() != "identity":
            raise ISOError("invalid_response")
        return response
    except Exception:
        response.close()
        raise


def parse_manifest(source, raw):
    if len(raw) > MAX_MANIFEST:
        raise ISOError("manifest_large")
    try:
        lines = raw.decode("ascii").splitlines()
    except UnicodeError as exc:
        raise ISOError("manifest_invalid") from exc
    entries = {}
    for line in lines:
        # GNU sha256sum format: hex, separator, mode marker, filename.
        match = re.fullmatch(r"([0-9a-fA-F]{64}) [ *](.+)", line)
        if not match:
            continue
        digest, filename = match.groups()
        if filename.startswith("./"):
            filename = filename[2:]
        if not source.matches(filename):
            continue
        digest = digest.lower()
        if filename in entries and entries[filename] != digest:
            raise ISOError("manifest_invalid")
        entries[filename] = digest
    if not entries:
        raise ISOError("no_image")
    return entries


def version_key(filename):
    return tuple(int(part) for part in re.search(r"\d+(?:\.\d+)+", filename).group().split("."))


def check_cancel(cancel):
    if cancel is not None and cancel.is_set():
        raise ISOError("cancelled")


def manifest(source, cancel=None, opener=open_official):
    check_cancel(cancel)
    with opener(source, "SHA256SUMS") as response:
        raw = bytearray()
        while True:
            check_cancel(cancel)
            block = response.read(min(65536, MAX_MANIFEST + 1 - len(raw)))
            if not block:
                break
            raw.extend(block)
            if len(raw) > MAX_MANIFEST:
                raise ISOError("manifest_large")
    check_cancel(cancel)
    return parse_manifest(source, raw)


@dataclass(frozen=True)
class Progress:
    phase: str
    received: int = 0
    total: int | None = None
    rate: float = 0.0


@dataclass(frozen=True)
class Result:
    path: Path
    sha256: str
    size: int


def stream_hash(reader, writer=None, total=None, cancel=None, progress=lambda _: None, free_dir=None):
    digest = hashlib.sha256()
    count = 0
    start = last = time.monotonic()
    progress(Progress("transfer" if writer else "verify", 0, total))
    while True:
        check_cancel(cancel)
        block = reader.read(CHUNK)
        if not block:
            break
        check_cancel(cancel)
        count += len(block)
        if writer and (count > MAX_ISO or (total is not None and count > total)):
            raise ISOError("size_invalid")
        if writer:
            if free_dir is not None and shutil.disk_usage(free_dir).free < len(block):
                raise ISOError("space")
            writer.write(block)
        digest.update(block)
        now = time.monotonic()
        if now - last >= .2:
            progress(Progress("transfer" if writer else "verify", count, total, count / max(now-start, .001)))
            last = now
    check_cancel(cancel)
    if not count or (total is not None and count != total):
        raise ISOError("size_invalid")
    progress(Progress("transfer" if writer else "verify", count, total, count / max(time.monotonic()-start, .001)))
    return digest.hexdigest(), count


def publish(temp, destination):
    # Windows rename fails when destination exists. POSIX link is atomic,
    # non-overwriting and creates no partially published .iso.
    if os.name == "nt":
        os.rename(temp, destination)
    else:
        os.link(temp, destination)


def download(source, directory, cancel=None, progress=lambda _: None, opener=open_official):
    directory = Path(directory).resolve(strict=True)
    if not directory.is_dir():
        raise ISOError("destination")
    progress(Progress("manifest"))
    entries = manifest(source, cancel, opener)
    filename = max(entries, key=version_key)
    expected = entries[filename]
    destination = directory / filename
    if os.path.lexists(destination):
        raise ISOError("exists")
    temp = None
    try:
        check_cancel(cancel)
        with opener(source, filename) as response:
            length = response.headers.get("Content-Length")
            if length is not None:
                if not length.isascii() or not length.isdecimal():
                    raise ISOError("size_invalid")
                total = int(length)
                if not 0 < total <= MAX_ISO:
                    raise ISOError("size_invalid")
                if shutil.disk_usage(directory).free < total:
                    raise ISOError("space")
            else:
                total = None
            with tempfile.NamedTemporaryFile(dir=directory, prefix=".tuxadvisor-", suffix=".part", delete=False) as out:
                temp = Path(out.name)
                actual, size = stream_hash(response, out, total, cancel, progress, directory)
                out.flush()
                os.fsync(out.fileno())
        check_cancel(cancel)
        if not hmac.compare_digest(actual, expected):
            raise ISOError("checksum")
        # Re-read the on-disk bytes before exposing the verified file.
        with temp.open("rb") as stored:
            actual, _ = stream_hash(stored, total=size, cancel=cancel, progress=progress)
        if not hmac.compare_digest(actual, expected):
            raise ISOError("checksum")
        check_cancel(cancel)
        try:
            publish(temp, destination)
        except FileExistsError as exc:
            raise ISOError("exists") from exc
        return Result(destination, actual, size)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def verify(source, path, cancel=None, progress=lambda _: None, opener=open_official):
    path = Path(path)
    if not source.matches(path.name) or not path.is_file():
        raise ISOError("invalid_name")
    progress(Progress("manifest"))
    entries = manifest(source, cancel, opener)
    if path.name not in entries:
        raise ISOError("no_image")
    with path.open("rb") as reader:
        actual, size = stream_hash(reader, total=os.fstat(reader.fileno()).st_size,
                                   cancel=cancel, progress=progress)
    if not hmac.compare_digest(actual, entries[path.name]):
        raise ISOError("checksum")
    return Result(path, actual, size)
