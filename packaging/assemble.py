"""Create the USB-ready directory and SHA256 list from validated native builds."""
from pathlib import Path
import hashlib
import shutil
import sys

root = Path(__file__).resolve().parents[1]
output = Path(sys.argv[1]).resolve()
available = []
for name, exe in (("Windows-x64", "TuxAdvisor.exe"), ("Linux-x64", "TuxAdvisor"), ("Linux-x86", "TuxAdvisor")):
    binary = output / name / exe
    if not binary.is_file():
        if name == "Linux-x86":
            print("Linux-x86 absent: experimental build not validated; not distributed.")
            continue
        raise SystemExit(f"Missing native build: {binary}")
    if binary.stat().st_size < 1_000_000:
        raise SystemExit(f"Invalid native build: {binary}")
    available.append(name)
(output / "PLATEFORMES.txt").write_text("Binaires validés / Validated binaries:\n" + "\n".join(available) + "\n",
                                      encoding="utf-8")
for name in ("Rapports", "ISO"):
    directory = output / name
    directory.mkdir(exist_ok=True)
    (directory / "README.txt").write_text("Dossier libre / User files.\n", encoding="utf-8")
for source, target in (("packaging/Lancer-Linux.sh", "Lancer-Linux.sh"),
                       ("packaging/Lancer-Windows.cmd", "Lancer-Windows.cmd"),
                       ("docs/portable.md", "README-Portable.md"), ("LICENSE", "LICENSE")):
    shutil.copyfile(root / source, output / target)
(output / "Lancer-Linux.sh").chmod(0o755)
with (output / "SHA256SUMS.txt").open("w", encoding="utf-8") as manifest:
    for binary in sorted(output.glob("*/TuxAdvisor*")):
        if binary.is_file():
            with binary.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            manifest.write(f"{digest}  {binary.relative_to(output).as_posix()}\n")
