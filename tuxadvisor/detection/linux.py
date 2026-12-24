"""Read-only Linux inventory. External utilities are optional."""
import os
import platform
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


def collect():
    model = read('/sys/class/dmi/id/product_name') or read('/proc/device-tree/model')
    cpu = next((line.partition(":")[2].strip()
                for line in read("/proc/cpuinfo").splitlines()
                if line.partition(":")[0].strip() == "model name"), "")
    memory = next((line.split()[1] for line in read("/proc/meminfo").splitlines()
                   if line.startswith("MemTotal:") and len(line.split()) > 1), "0")
    if not cpu and model.startswith('Apple '):
        cpu = next((name.strip() for name in model.split('(') if name.startswith('M')), '').rstrip(')')
    board = " ".join(read("/sys/class/dmi/id/" + key)
                     for key in ("board_vendor", "board_name")).strip()
    cores, threads = topology(Path('/sys/devices/system/cpu'))
    return {
        "native": arch(platform.machine()), "model": model,
        "cpu": [clean(cpu or read('/sys/devices/soc0/soc_id'))],
        "cores": cores, "threads": threads, "secure": secure_boot(),
        "ram": int(memory) * 1024, "gpu": graphics(Path('/sys/bus/pci/devices')),
        "disks": drives(Path('/sys/block')), "board": [board],
        "firmware": "UEFI" if Path("/sys/firmware/efi").is_dir() else None,
    }
