"""Run with python -m tuxadvisor from the repository root."""
import argparse
import platform
import subprocess
import sys

LABELS = {
    "fr": ("Processeur", "RAM", "Graphique", "Disques", "Carte mère",
           "Démarrage", "Inconnu", "Collecte impossible", "Système non pris en charge"),
    "en": ("CPU", "RAM", "Graphics", "Disks", "Motherboard",
           "Boot mode", "Unknown", "Inventory failed", "Unsupported system"),
}


def report(data, lang):
    labels = LABELS[lang]
    unknown = labels[6]

    def names(items):
        return ", ".join(filter(None, items)) or unknown

    disks = [f"{model or unknown} ({size / 1e9:.1f} GB)" if size else model
             for model, size in data["disks"]]
    values = [
        names(data["cpu"]),
        f"{data['ram'] / 2**30:.1f} GiB" if data["ram"] else unknown,
        names(data["gpu"]), names(disks), names(data["board"]),
        data["firmware"] or unknown,
    ]
    return "\n".join(f"{key:14} {value}" for key, value in zip(labels, values))


def main():
    parser = argparse.ArgumentParser(prog="tuxadvisor")
    parser.add_argument("--lang", choices=LABELS, default="fr")
    lang = parser.parse_args().lang
    system = platform.system()
    if system == "Windows":
        from .detection.windows import collect
    elif system == "Linux":
        from .detection.linux import collect
    else:
        print(LABELS[lang][8], file=sys.stderr)
        return 2
    try:
        data = collect()
        print(f"TuxAdvisor 0.1-dev | {system} | {platform.machine()}")
        print(report(data, lang))
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as error:
        print(f"{LABELS[lang][7]} ({type(error).__name__})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
