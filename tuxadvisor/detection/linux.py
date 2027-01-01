"""Read-only Linux inventory. External utilities are optional."""
import os
import platform
import shlex
from pathlib import Path
from ..hardware import arch, clean, command, disk_label, gpu_label


def read(path):
    try:
        return Path(path).read_text(errors="replace").strip().rstrip("\0")
    except OSError:
        return ""


def secure_boot():
    path = Path("/sys/firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c")
    try:
        raw = path.read_bytes()
        if len(raw) == 5 and raw[4] in (0, 1):
            return raw[4]
    except OSError:
        pass
    return None


def topology(root):
    cores = set()
    threads = 0
    complete = True
    for cpu in root.glob("cpu[0-9]*"):
        if read(cpu / "online") == '0':
            continue
        threads += 1
        siblings = read(cpu / "topology/thread_siblings_list")
        if not siblings:
            complete = False
        cores.add(siblings)
    return (len(cores) if complete and cores else None, threads or os.cpu_count())


def graphics(root):
    cards = []
    for device in sorted(root.glob("*")):
        if not read(device / "class").startswith("0x03"):
            continue
        vendor = read(device / "vendor").removeprefix("0x")
        model = read(device / "device").removeprefix("0x")
        name = command("lspci", "-s", device.name).partition(": ")[2]
        if not name:
            name = f"PCI {vendor}:{model}" if vendor and model else device.name
        size = read(device / "mem_info_vram_total")
        if vendor == '10de':
            mb = command("nvidia-smi", "-i", device.name, "--query-gpu=memory.total",
                         "--format=csv,noheader,nounits")
            if mb.isdigit():
                size = str(int(mb) << 20)
        if 'Raphael' in name and vendor == '1002':
            name = 'AMD Radeon Graphics (' + name + ')'
            cards.append(gpu_label(name, integrated=True))
        else:
            cards.append(gpu_label(name, int(size) if size.isdigit() else None))
    return cards


def drives(root):
    buses = {}
    for line in command("lsblk", "-dn", "-o", "KNAME,TRAN").splitlines():
        fields = line.split()
        if len(fields) == 2:
            buses[fields[0]] = fields[1].upper()
    result = []
    for disk in sorted(root.glob("*")):
        if disk.name.startswith(("loop", "ram", "zram", "dm-", "md", "sr")):
            continue
        sectors = read(disk / "size")
        if not sectors.isdigit() or not int(sectors):
            continue
        bus = buses.get(disk.name) or ('NVMe' if disk.name.startswith('nvme') else '')
        media = {'1': 'HDD', '0': 'SSD'}.get(read(disk / 'queue/rotational')) if bus.upper() in (
            'SATA', 'ATA', 'SAS', 'NVME') else None
        name = read(disk / "device/model") or disk.name
        result.append((disk_label(name, bus, media), int(sectors) * 512))
    return result


def os_release(raw):
    fields = {}
    for line in raw.splitlines():
        key, sep, value = line.partition("=")
        if sep and key in ("ID", "PRETTY_NAME", "VERSION_ID", "VARIANT"):
            try:
                fields[key] = " ".join(shlex.split(value))
            except ValueError:
                continue
    return fields


def distribution():
    return os_release(read("/etc/os-release") or read("/usr/lib/os-release")).get("PRETTY_NAME")


def desktop_info(env):
    raw = env.get("XDG_CURRENT_DESKTOP", "") or env.get("DESKTOP_SESSION", "")
    tokens = raw.lower().replace(";", ":").split(":")
    if any(v in ("kde", "plasma", "plasmawayland", "kubuntu") for v in tokens):
        desktop = "KDE Plasma"
        version = env.get("KDE_SESSION_VERSION", "")
        if version.isdigit():
            desktop += " " + version
    else:
        known = {"gnome": "GNOME", "xfce": "Xfce", "lxqt": "LXQt",
                 "lxde": "LXDE", "cinnamon": "Cinnamon", "mate": "MATE",
                 "budgie": "Budgie", "ubuntu": "GNOME (Ubuntu session)"}
        desktop = next((known[t] for t in tokens if t in known), None)
    session = env.get("XDG_SESSION_TYPE", "").lower()
    return desktop, session if session in ("x11", "wayland", "tty") else None


def variant_info(fields, desktop):
    if fields.get("VARIANT"):
        return fields["VARIANT"]
    if fields.get("ID") != "ubuntu":
        return None
    # KDE alone is not proof of Kubuntu; require the flavour metapackage.
    if desktop and desktop.startswith("KDE Plasma"):
        status = command("dpkg-query", "-W", "-f=${Status}", "kubuntu-desktop")
        if status == "install ok installed":
            pretty = fields.get("PRETTY_NAME", "")
            return pretty.replace("Ubuntu", "Kubuntu", 1) if pretty.startswith("Ubuntu") else ("Kubuntu " + fields.get("VERSION_ID", "")).strip()
    return None


def memory_info(raw):
    values = {}
    for line in raw.splitlines():
        key, _, content = line.partition(":")
        fields = content.split()
        if key in ("MemTotal", "MemAvailable") and len(fields) == 2 and fields[0].isdigit() and fields[1] == "kB":
            values[key] = int(fields[0]) * 1024
    return values.get("MemTotal"), values.get("MemAvailable")


def installed_memory(raw):
    """Sum only complete, unambiguous DMI type 17 capacities."""
    if not raw:
        return None
    import re
    sections = re.split(r"(?m)^Handle .*?DMI type 17,.*$", raw)[1:]
    if not sections:
        return None
    total = 0
    for section in sections:
        match = re.search(r"(?m)^\s*Size:\s*(.*?)\s*$", section)
        if not match:
            return None
        value = match.group(1)
        if value == "No Module Installed":
            continue
        size = re.fullmatch(r"(\d+)\s+(KB|MB|GB|TB)", value)
        if not size:
            return None
        total += int(size.group(1)) * 1024 ** (("KB", "MB", "GB", "TB").index(size.group(2)) + 1)
    return total or None


def collect():
    model = read('/sys/class/dmi/id/product_name') or read('/proc/device-tree/model')
    cpu = next((line.partition(":")[2].strip()
                for line in read("/proc/cpuinfo").splitlines()
                if line.partition(":")[0].strip() == "model name"), "")
    usable, available = memory_info(read("/proc/meminfo"))
    fields = os_release(read("/etc/os-release") or read("/usr/lib/os-release"))
    desktop, session = desktop_info(os.environ)
    installed = installed_memory(command("dmidecode", "--type", "17"))
    # Inaccessible or inconsistent firmware data is never guessed.
    if installed and usable and installed < usable:
        installed = None
    if not cpu and model.startswith('Apple '):
        cpu = next((name.strip() for name in model.split('(') if name.startswith('M')), '').rstrip(')')
    board = " ".join(read("/sys/class/dmi/id/" + key)
                     for key in ("board_vendor", "board_name")).strip()
    cores, threads = topology(Path('/sys/devices/system/cpu'))
    return {
        "native": arch(platform.machine()), "model": None if model.lower() in ("system product name", "default string", "to be filled by o.e.m.") else model,
        "distribution": fields.get("PRETTY_NAME"), "variant": variant_info(fields, desktop),
        "desktop": desktop, "session_type": session,
        "ram_installed": installed, "ram_usable": usable, "ram_available": available,
        "cpu": [clean(cpu or read('/sys/devices/soc0/soc_id'))],
        "cores": cores, "threads": threads, "secure": secure_boot(),
        "ram": usable, "gpu": graphics(Path('/sys/bus/pci/devices')),
        "disks": drives(Path('/sys/block')), "board": [board],
        "firmware": "UEFI" if Path("/sys/firmware/efi").is_dir() else None,
    }
