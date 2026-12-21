"""Best-effort inventory from procfs and sysfs."""
from pathlib import Path


def read(path):
    try:
        return Path(path).read_text(errors="replace").strip()
    except OSError:
        return ""


def collect():
    cpu = next((line.partition(":")[2].strip()
                for line in read("/proc/cpuinfo").splitlines()
                if line.partition(":")[0].strip() == "model name"), "")
    memory = next((line.split()[1] for line in read("/proc/meminfo").splitlines()
                   if line.startswith("MemTotal:")), "0")
    graphics = []
    for device in sorted(Path("/sys/bus/pci/devices").glob("*")):
        if read(device / "class").startswith("0x03"):
            vendor = read(device / "vendor").removeprefix("0x")
            model = read(device / "device").removeprefix("0x")
            if vendor and model:
                graphics.append(f"PCI {vendor}:{model}")
    disks = []
    for disk in sorted(Path("/sys/block").glob("*")):
        if disk.name.startswith(("loop", "ram", "zram", "dm-", "md", "sr")):
            continue
        sectors = read(disk / "size")
        if sectors.isdigit() and int(sectors):
            disks.append((read(disk / "device/model") or disk.name, int(sectors) * 512))
    board = " ".join(read("/sys/class/dmi/id/" + key)
                     for key in ("board_vendor", "board_name")).strip()
    return {
        "cpu": [cpu], "ram": int(memory) * 1024, "gpu": graphics,
        "disks": disks, "board": [board],
        "firmware": "UEFI" if Path("/sys/firmware/efi").is_dir() else None,
    }
