"""Local, explainable upgrade guidance; not a parts compatibility checker.

Thresholds express a rough comfort target, not distro requirements or benchmarks.
No system access, networking, package installation or purchasing takes place here.
"""
from math import isfinite
from .recommend import USES

GIB = 2 ** 30
# Indicative desktop-use targets; actual workload and distro can vary widely.
RAM_TARGETS = {"general": 8, "gaming": 16, "development": 16, "server": None, "media": 8}
USAGE_LABELS = {
    "fr": dict(zip(USES, ("Usage courant", "Jeux", "Développement", "Serveur", "Multimédia"))),
    "en": dict(zip(USES, ("General use", "Gaming", "Development", "Server", "Media"))),
}


def positive(value):
    """Treat absent, nonnumeric or implausible measurement values as unknown."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0 and isfinite(value)


def issue(code, level, **facts):
    return {"code": code, "level": level, "facts": facts}


def assess(hardware, usage="general"):
    """Return ordered observations with stable codes, severity and measured facts."""
    if usage not in USES:
        raise ValueError("Invalid usage profile")
    findings = []
    installed, usable = hardware.get("ram_installed"), hardware.get("ram_usable")
    # Prefer the OS-visible amount for planning, but never confuse it with installed RAM.
    # A legacy 'ram' field is ambiguous across operating systems.
    capacity = usable if positive(usable) else installed if positive(installed) else None
    target = RAM_TARGETS[usage]
    if capacity is None:
        findings.append(issue("ram_unknown", "check"))
    elif target is None:
        findings.append(issue("ram_server", "check", capacity=capacity / GIB))
    else:
        source = "usable" if positive(usable) else "installed"
        if capacity < target * GIB:
            findings.append(issue("ram_low", "consider", capacity=capacity / GIB,
                                  source=source, target=target))
        else:
            findings.append(issue("ram_target", "info", capacity=capacity / GIB,
                                  source=source, target=target))
    available = hardware.get("ram_available")
    if positive(usable) and isinstance(available, (int, float)) and not isinstance(available, bool) and isfinite(available) and 0 <= available <= usable:
        if available < usable * .15:
            findings.append(issue("ram_snapshot", "check", available=available / GIB))

    # Disk labels append explicit media type, e.g. "Model · SATA · HDD".
    # Capacity, bus or model alone do not prove a disk type or system volume.
    types = []
    for disk in hardware.get("disks") or []:
        if isinstance(disk, (tuple, list)) and len(disk) == 2 and isinstance(disk[0], str):
            tail = disk[0].split(" · ")[-1]
            types.append(tail if len(disk[0].split(" · ")) > 1 and tail in ("HDD", "SSD") else None)
        else:
            types.append(None)
    if "HDD" in types:
        findings.append(issue("disk_mixed" if "SSD" in types else "disk_hdd", "consider",
                              hdd=types.count("HDD"), ssd=types.count("SSD")))
    elif "SSD" in types:
        findings.append(issue("disk_ssd", "info", ssd=types.count("SSD")))
    if not types or None in types:
        findings.append(issue("disk_unknown", "check"))
    findings.append(issue("disk_free", "check"))

    cores = hardware.get("cores")
    if not positive(cores):
        findings.append(issue("cpu_unknown", "check"))
    elif cores <= 2 and usage != "server":
        findings.append(issue("cpu_few", "consider", cores=int(cores)))
    else:
        findings.append(issue("cpu_test", "info", cores=int(cores)))

    gpus = [g for g in (hardware.get("gpu") or []) if isinstance(g, str) and g.strip()]
    if not gpus:
        findings.append(issue("gpu_unknown", "check"))
    elif usage == "gaming":
        findings.append(issue("gpu_gaming", "check"))
    if any("NVIDIA" in name.upper() or "GEFORCE" in name.upper() for name in gpus):
        findings.append(issue("gpu_nvidia", "check"))

    arch = hardware.get("native")
    if arch == "x86":
        findings.append(issue("arch_32", "check"))
    elif arch in ("ARM64", "ARM32"):
        findings.append(issue("arch_arm", "check"))
    elif not arch or arch != "x86-64":
        findings.append(issue("arch_unknown", "check"))
    return findings


TEXT = {
    "fr": {
        "intro": "Pistes indicatives, pas un diagnostic de panne ni une liste d'achat. Aucun changement matériel ou logiciel n'est effectué.",
        "levels": {"consider": "À envisager", "check": "À vérifier", "info": "Information"},
        "sources": {"usable": "utilisables", "installed": "installés"},
        "ram_unknown": ("Mémoire", "Capacité installée/utilisable inconnue : vérifier la mémoire réelle. Aucune quantité à ajouter ne peut être déduite."),
        "ram_server": ("Mémoire", "{capacity:.1f} GiB détectés. Dimensionner la RAM selon les services, utilisateurs et charges réels."),
        "ram_low": ("Mémoire", "{capacity:.1f} GiB {source} ; repère de confort indicatif : {target} GiB. Tester un bureau léger et le multitâche. Envisager davantage de RAM seulement après contrôle des modules, limites et compatibilité de la machine."),
        "ram_target": ("Mémoire", "{capacity:.1f} GiB {source} ; repère indicatif de {target} GiB atteint. Pas d'ajout conseillé sur ce seul critère ; tester les usages réels."),
        "ram_snapshot": ("Mémoire disponible", "{available:.1f} GiB disponibles au moment du scan. Mesurer sur plusieurs sessions avant de conclure à un manque de mémoire."),
        "disk_hdd": ("Stockage", "{hdd} disque(s) HDD identifié(s). Si le système est sur un HDD, envisager un SSD compatible pour la réactivité. Vérifier le format, le connecteur et la possibilité de remplacement."),
        "disk_mixed": ("Stockage", "{hdd} HDD et {ssd} SSD identifiés. Privilégier un SSD déjà présent pour Linux si adapté ; le disque système n'est pas identifié. Aucune acquisition n'est déduite."),
        "disk_ssd": ("Stockage", "{ssd} SSD identifié(s). Pas de remplacement conseillé sur le seul type de stockage."),
        "disk_unknown": ("Type de stockage", "Un ou plusieurs types de disques sont inconnus, ou aucun disque n'a été détecté. Vérifier avant toute décision."),
        "disk_free": ("Espace libre", "La capacité des disques n'est pas l'espace libre. Vérifier les partitions, sauvegardes et exigences de la distribution avant l'installation."),
        "cpu_unknown": ("Processeur", "Nombre de cœurs inconnu. Tester la réactivité sur le matériel réel."),
        "cpu_few": ("Processeur", "{cores} cœur(s) détecté(s). Tester un environnement léger et les applications prévues. Aucun changement de CPU n'est déduit ; vérifier socket, firmware, refroidissement et possibilité de remplacement."),
        "cpu_test": ("Processeur", "{cores} cœur(s) détecté(s). Ce nombre ne mesure pas les performances ; tester les charges réelles avant d'envisager un remplacement."),
        "gpu_unknown": ("Graphique", "GPU non identifié. Vérifier la détection et les pilotes avant toute décision."),
        "gpu_gaming": ("Graphique / jeux", "Tester les jeux visés, pilotes, résolution et performances avant d'envisager un changement de GPU. Le nom du GPU seul ne suffit pas."),
        "gpu_nvidia": ("Graphique NVIDIA", "Vérifier la disponibilité du pilote compatible avec le modèle exact, le noyau et Secure Boot ; un changement de GPU n'est pas déduit."),
        "arch_32": ("Architecture 32 bits", "Architecture x86 détectée : vérifier si une installation 32 bits est encore prise en charge. La capacité du CPU à démarrer en 64 bits n'est pas établie."),
        "arch_arm": ("Architecture ARM", "Vérifier le modèle exact, firmware, pilotes et possibilité de remplacement ; ARM seul ne garantit pas la compatibilité Linux."),
        "arch_unknown": ("Architecture", "Architecture inconnue ou hors cible x86-64/ARM/x86 : vérifier la plateforme exacte."),
        "limits": "Les slots libres, capacité maximale, format de RAM, connecteurs, socket, alimentation, état des disques et possibilité de remplacement ne sont pas établis. Ne pas acheter de composant sur la seule base de ce rapport."
    },
    "en": {
        "intro": "Indicative advice, not a fault diagnosis or shopping list. No hardware or software changes are made.",
        "levels": {"consider": "Consider", "check": "Check", "info": "Information"},
        "sources": {"usable": "usable", "installed": "installed"},
        "ram_unknown": ("Memory", "Installed/usable capacity is unknown. Verify actual memory; no upgrade amount can be inferred."),
        "ram_server": ("Memory", "{capacity:.1f} GiB detected. Size RAM for actual services, users and workload."),
        "ram_low": ("Memory", "{capacity:.1f} GiB {source}; indicative comfort target: {target} GiB. Try a lightweight desktop and multitasking. Consider more RAM only after checking modules, limits and machine compatibility."),
        "ram_target": ("Memory", "{capacity:.1f} GiB {source}; indicative {target} GiB target met. No upgrade suggested from this criterion alone; test actual workloads."),
        "ram_snapshot": ("Available memory", "{available:.1f} GiB available at scan time. Measure across several sessions before concluding there is a memory shortage."),
        "disk_hdd": ("Storage", "{hdd} HDD(s) identified. If the OS is on an HDD, consider a compatible SSD for responsiveness. Check form factor, connector and replaceability."),
        "disk_mixed": ("Storage", "{hdd} HDD(s) and {ssd} SSD(s) identified. Prefer an existing suitable SSD for Linux; system disk not identified. No purchase inferred."),
        "disk_ssd": ("Storage", "{ssd} SSD(s) identified. No replacement suggested from storage type alone."),
        "disk_unknown": ("Storage type", "Some disk types are unknown, or no disks were detected. Verify before deciding."),
        "disk_free": ("Free space", "Disk capacity is not free space. Check partitions, backups and distribution requirements before installation."),
        "cpu_unknown": ("Processor", "Core count unknown. Test responsiveness on the actual device."),
        "cpu_few": ("Processor", "{cores} core(s) detected. Try a lightweight environment and intended applications. No CPU replacement inferred; check socket, firmware, cooling and replaceability."),
        "cpu_test": ("Processor", "{cores} core(s) detected. Core count does not measure performance; test real workloads before considering replacement."),
        "gpu_unknown": ("Graphics", "GPU not identified. Verify detection and drivers before deciding."),
        "gpu_gaming": ("Graphics / gaming", "Test intended games, drivers, resolution and performance before considering a GPU change. GPU name alone is insufficient."),
        "gpu_nvidia": ("NVIDIA graphics", "Check driver support for this exact model, kernel and Secure Boot; no GPU replacement inferred."),
        "arch_32": ("32-bit architecture", "x86 architecture detected: verify 32-bit installation support. CPU ability to boot a 64-bit OS is not established."),
        "arch_arm": ("ARM architecture", "Check exact model, firmware, drivers and replaceability; ARM alone does not guarantee Linux compatibility."),
        "arch_unknown": ("Architecture", "Architecture unknown or outside x86-64/ARM/x86 scope: check the exact platform."),
        "limits": "Free slots, maximum supported capacity, RAM format, connectors, socket, power supply, disk health and replaceability are not established. Do not buy components based on this report alone."
    }
}


def format_assessment(findings, lang="fr"):
    words = TEXT[lang]
    lines = [words["intro"], ""]
    for finding in findings:
        title, template = words[finding["code"]]
        facts = dict(finding["facts"])
        if "source" in facts:
            facts["source"] = words["sources"][facts["source"]]
        lines.extend([f'[{words["levels"][finding["level"]]}] {title}',
                      template.format(**facts), ""])
    lines.append(words["limits"])
    return "\n".join(lines)
