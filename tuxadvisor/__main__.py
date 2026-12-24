"""Run with python -m tuxadvisor from the repository root."""
import argparse
import platform
import subprocess
import sys
from .hardware import runtime

LABELS = {
    "fr": ("Processeur", "RAM", "Graphique", "Disques", "Carte mère",
           "Démarrage", "Inconnu", "Collecte impossible", "Système non pris en charge"),
    "en": ("CPU", "RAM", "Graphics", "Disks", "Motherboard",
           "Boot mode", "Unknown", "Inventory failed", "Unsupported system"),
}


def report(data, lang):
    labels = LABELS[lang]
    unknown = labels[6]

    fr = lang == 'fr'
    lines = []

    def row(title, value):
        lines.append(f"{title:<17} {value or unknown}")

    def group(title, values):
        for i, value in enumerate(values or [None]):
            row(title if not i else "", value)

    native = data.get("native")
    row("Architecture", native)
    row("Python", runtime())
    if native == "ARM64" and runtime() in ("x86", "x86-64"):
        row("Mode", "Émulation" if fr else "Emulation")
    row("Modèle" if fr else "Model", data.get("model"))
    group(labels[0], data["cpu"])
    row("Cœurs" if fr else "Cores", data.get("cores"))
    row("Threads", data.get("threads"))
    row(labels[1], f"{data['ram'] / 2**30:.1f} GiB" if data["ram"] else None)
    group(labels[2], data["gpu"])
    group(labels[3], [f"{model or unknown} ({size / 1e9:.1f} GB)" if size else model
                      for model, size in data["disks"]])
    group(labels[4], data["board"])
    row(labels[5], data["firmware"])
    states = ("Désactivé", "Activé") if fr else ("Disabled", "Enabled")
    secure = data.get("secure")
    row("Secure Boot", states[secure] if secure in (0, 1) else None)
    if native == "ARM64":
        print_note = ("ARM64 détecté. Vérifier la compatibilité Linux du modèle exact."
                      if fr else "ARM64 detected. Check Linux support for this exact device.")
        lines.append(print_note)
    return "\n".join(lines)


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
        print(f"TuxAdvisor 0.2.0 | {system}")
        print(report(data, lang))
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as error:
        print(f"{LABELS[lang][7]} ({type(error).__name__})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
