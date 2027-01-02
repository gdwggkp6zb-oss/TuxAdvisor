"""Native one-file build and smoke-test of the resulting executable."""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig

ROOT = Path(__file__).resolve().parents[1]


def run(*args, **kwargs):
    return subprocess.run(args, cwd=ROOT, check=True, **kwargs)


def copy_notices(destination):
    notices = destination / "Licences-tierces"
    notices.mkdir()
    # Python's distribution licence includes the bundled-component notices.
    for path in (Path(sys.base_prefix) / "LICENSE.txt", Path(sys.base_prefix) / "LICENSE"):
        if path.is_file():
            shutil.copyfile(path, notices / "Python-LICENSE.txt")
            break
    if sys.platform == "linux":
        # Debian's package copyright records cover Python, Tcl/Tk, and system
        # libraries collected by PyInstaller. Include the build package list.
        for path in sorted(Path("/usr/share/doc").glob("*/copyright")):
            if path.is_file():
                shutil.copyfile(path, notices / (path.parent.name + ".copyright"))
        result = run("dpkg-query", "-W", "-f=${Package}\t${Version}\n", capture_output=True, text=True)
        (notices / "Debian-packages.txt").write_text(result.stdout, encoding="utf-8")
    else:
        for path in Path(sys.base_prefix).glob("tcl/**/license.terms"):
            shutil.copyfile(path, notices / (path.parent.name + "-license.terms"))
    distribution = importlib.metadata.distribution("pyinstaller")
    for item in distribution.files or ():
        if item.name.lower().startswith(("license", "copying")):
            path = Path(distribution.locate_file(item))
            if path.is_file():
                shutil.copyfile(path, notices / ("PyInstaller-" + item.name))
    (notices / "Sources.txt").write_text(
        "Python: https://www.python.org/downloads/source/\n"
        "Tcl/Tk: https://www.tcl.tk/software/tcltk/\n"
        "PyInstaller: https://github.com/pyinstaller/pyinstaller/releases\n"
        "Debian source packages: https://sources.debian.org/\n"
        "TuxAdvisor: https://github.com/gdwggkp6zb-oss/TuxAdvisor\n"
        "Distribution de test, conserver les notices tierces.\n",
        encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", choices=("Windows-x64", "Linux-x64", "Linux-x86"), required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "portable")
    args = parser.parse_args()
    expected = "x86" if args.target == "Linux-x86" else "x86-64"
    sys.path.insert(0, str(ROOT))
    from tuxadvisor.hardware import runtime
    from tuxadvisor import __version__
    assert runtime() == expected, (runtime(), expected)
    assert (sys.platform == "win32") == args.target.startswith("Windows")
    target = args.output.resolve() / args.target
    target.mkdir(parents=True, exist_ok=False)
    run(sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile",
        "--name", "TuxAdvisor", "--paths", str(ROOT),
        "--add-data", str(ROOT / "tuxadvisor/data/distributions.json") + ":tuxadvisor/data",
        "--distpath", str(target), "--workpath", str(ROOT / "build" / args.target),
        "--specpath", str(ROOT / "build"), str(ROOT / "packaging/entry.py"))
    executable = target / ("TuxAdvisor.exe" if sys.platform == "win32" else "TuxAdvisor")
    # Real binary execution; ensure the result is frozen, not the source script.
    prefix = ["xvfb-run", "-a"] if sys.platform == "linux" else []
    result = run(*prefix, str(executable), "--self-test", capture_output=True, text=True)
    print(result.stdout)
    assert json.loads(result.stdout.strip().splitlines()[-1]) == {
        "version": __version__, "frozen": True, "architecture": expected, "gui": True, "catalogue": 14}
    result = run(str(executable), "--catalog-json", capture_output=True, text=True, encoding="utf-8",
                 env={**os.environ, "PYTHONUTF8": "1"})
    assert len(json.loads(result.stdout)["entries"]) == 14
    result = run(str(executable), "--version", capture_output=True, text=True)
    assert result.stdout.strip() == __version__
    copy_notices(target)
    shutil.copyfile(ROOT / "LICENSE", target / "LICENSE")
    print("Portable validated:", args.target)


if __name__ == "__main__":
    main()
