"""Pure presentation functions shared by the GUI and CLI."""
from .hardware import runtime

LABELS = {
    "fr": ("Système", "Processeur", "Mémoire", "Graphique", "Stockage", "Carte mère et démarrage"),
    "en": ("System", "Processor", "Memory", "Graphics", "Storage", "Motherboard and boot"),
}


def sections(data, lang="fr", python_arch=None):
    fr = lang == "fr"
    unknown = "Inconnu" if fr else "Unknown"
    def value(v):
        return unknown if v is None or v == "" else str(v)
    def gib(v):
        return f"{v / 2**30:.1f} GiB" if isinstance(v, (int, float)) and v >= 0 else unknown
    def rows(title, items):
        return [(title, value(v)) for v in (items or [None])]
    native = data.get("native")
    python_arch = python_arch or runtime()
    system = [("Architecture", value(native)), ("Python", value(python_arch)),
              ("Modèle" if fr else "Model", value(data.get("model"))),
              ("OS / Distribution", value(data.get("distribution")))]
    if native == "ARM64" and python_arch in ("x86", "x86-64"):
        system.append(("Mode", "Émulation" if fr else "Emulation"))
    for key, label in (("variant", "Variante" if fr else "Flavour"), ("desktop", "Bureau" if fr else "Desktop"), ("session_type", "Session")):
        if data.get(key):
            system.append((label, value(data[key])))
    processor = rows("CPU", data.get("cpu")) + [
        ("Cœurs" if fr else "Cores", value(data.get("cores"))),
        ("Threads", value(data.get("threads")))]
    installed = data.get("ram_installed")
    usable = data.get("ram_usable")
    # Keep displaying legacy reports that only supplied 'ram'.
    memory = [("RAM installée" if fr else "Installed RAM", gib(installed)),
              ("RAM utilisable" if fr else "Usable RAM", gib(usable)),
              ("RAM disponible" if fr else "Available RAM", gib(data.get("ram_available")))]
    if installed is None and usable is None and data.get("ram") is not None:
        memory.append(("RAM", gib(data["ram"])))
    graphics = rows("GPU", data.get("gpu"))
    storage = rows("Disque" if fr else "Disk", [
        f"{name or unknown} ({size / 1e9:.1f} GB)" if size else name
        for name, size in data.get("disks", [])])
    secure = data.get("secure")
    states = ("Désactivé", "Activé") if fr else ("Disabled", "Enabled")
    firmware = rows("Carte mère" if fr else "Motherboard", data.get("board")) + [
        ("Démarrage" if fr else "Boot mode", value(data.get("firmware"))),
        ("Secure Boot", states[secure] if secure in (0, 1) else unknown)]
    return list(zip(LABELS[lang], [system, processor, memory, graphics, storage, firmware]))


def report(data, lang="fr", python_arch=None):
    lines = []
    for label, rows in sections(data, lang, python_arch):
        lines.append(f"[{label}]")
        lines.extend(f"{key:<20} {value}" for key, value in rows)
    if data.get("native") == "ARM64":
        lines.append("ARM64 détecté. Vérifier la compatibilité Linux du modèle exact."
                     if lang == "fr" else "ARM64 detected. Check Linux support for this exact device.")
    return "\n".join(lines)
