"""Read selected CIM properties in one Windows PowerShell process."""
import ctypes
import json
import subprocess
from pathlib import Path
import os
from ..hardware import clean, gpu_label, disk_label

SCRIPT = r"""
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$ErrorActionPreference = 'Stop'
function Read-Devices($class, $fields) {
    try {
        Get-CimInstance -ClassName $class -Property $fields -OperationTimeoutSec 5 |
            Select-Object -Property $fields
    } catch { return }
}
$secure = $null
try {
    $secure = Get-ItemPropertyValue 'HKLM:\SYSTEM\CurrentControlSet\Control\SecureBoot\State' UEFISecureBootEnabled -ErrorAction Stop
} catch {}
$storage = @()
try {
    $storage = @(Get-PhysicalDisk -ErrorAction Stop | ForEach-Object {
        [pscustomobject]@{DeviceId=$_.DeviceId; Size=$_.Size; BusType=[string]$_.BusType; MediaType=[string]$_.MediaType}
    })
} catch {}
$video = @(Get-ChildItem 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}' -ErrorAction SilentlyContinue |
    Where-Object { $_.PSChildName -match '^\d{4}$' } |
    ForEach-Object { Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue } |
    Select-Object DriverDesc,'HardwareInformation.qwMemorySize')
[ordered]@{
    video = $video
    secure = $secure
    storage = $storage
    system = @(Read-Devices Win32_ComputerSystem @('Model'))
    cpu = @(Read-Devices Win32_Processor @('Name','NumberOfCores','NumberOfLogicalProcessors','Architecture'))
    os = @(Read-Devices Win32_OperatingSystem @('Caption'))
    memory = @(Read-Devices Win32_PhysicalMemory @('Capacity'))
    gpu = @(Read-Devices Win32_VideoController @('Name'))
    disks = @(Read-Devices Win32_DiskDrive @('Model','Size','Index'))
    board = @(Read-Devices Win32_BaseBoard @('Manufacturer','Product'))
} | ConvertTo-Json -Depth 4 -Compress
"""


def native_arch(cpu):
    machine = ctypes.c_ushort()
    native = ctypes.c_ushort()
    try:
        api = ctypes.windll.kernel32
        if api.IsWow64Process2(ctypes.c_void_p(-1), ctypes.byref(machine), ctypes.byref(native)):
            result = {0xAA64: 'ARM64', 0x8664: 'x86-64', 0x14c: 'x86', 0x1c4: 'ARM32'}
            if native.value in result:
                return result[native.value]
    except (AttributeError, OSError):
        pass
    return {12: 'ARM64', 9: 'x86-64', 0: 'x86', 5: 'ARM32'}.get(cpu.get('Architecture'))


def disk(item, storage):
    size = int(item.get('Size') or 0)
    matches = [d for d in storage if item.get('Index') is not None
               and str(d.get('DeviceId')) == str(item['Index']) and size
               and int(d.get('Size') or 0) == size]
    info = matches[0] if len(matches) == 1 else {}
    bus = info.get('BusType')
    media = info.get('MediaType')
    name = item.get('Model') or ''
    label = disk_label(name, bus if bus in ('NVMe','SATA','USB','SAS','RAID','SCSI') else
                       ('NVMe' if name.startswith('NVMe ') else None),
                       media if media in ('SSD','HDD','SCM') else None)
    return label, size


def video(item, registry):
    name = item.get('Name')
    sizes = [r.get('HardwareInformation.qwMemorySize') for r in registry
             if name and r.get('DriverDesc') == name]
    size = sizes[0] if len(sizes) == 1 and isinstance(sizes[0], int) else 0
    return gpu_label(name, size if size > 0 else None)


def normalize(data):
    modules = [int(item.get("Capacity") or 0) for item in data["memory"]]
    cpu = data["cpu"]
    def total(key):
        values = [int(c.get(key) or 0) for c in cpu]
        return sum(values) if values and all(values) else None
    return {
        "native": native_arch(cpu[0] if cpu else {}),
        "model": next((i.get("Model") for i in data.get("system", []) if (i.get("Model") or "").lower() not in ("system product name", "default string", "to be filled by o.e.m.")), None),
        "ram_installed": sum(modules) if modules and all(modules) else None,
        "ram_usable": data.get("ram_usable"), "ram_available": data.get("ram_available"),
        "distribution": next((o.get("Caption") for o in data.get("os", [])), None),
        "secure": data.get("secure"),
        "cores": total("NumberOfCores"),
        "threads": total("NumberOfLogicalProcessors"),
        "cpu": [clean(item.get("Name")) for item in data["cpu"]],
        "ram": sum(modules) if modules and all(modules) else None,
        "gpu": [video(item, data.get("video", [])) for item in data["gpu"]],
        "disks": [disk(d, data.get("storage", [])) for d in data["disks"]],
        "board": [" ".join(filter(None, (b["Manufacturer"], b["Product"])))
                  for b in data["board"]],
        "firmware": data["firmware"],
    }


def boot_mode():
    """Ask Windows which firmware interface started this session."""
    value = ctypes.c_uint()
    try:
        if ctypes.windll.kernel32.GetFirmwareType(ctypes.byref(value)):
            return {1: "BIOS", 2: "UEFI"}.get(value.value)
    except (AttributeError, OSError):
        pass
    return None


def memory_status():
    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
            (key, ctypes.c_uint64) for key in
            ("total_phys", "avail_phys", "total_page", "avail_page",
             "total_virtual", "avail_virtual", "avail_extended")]
    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    try:
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return status.total_phys, status.avail_phys
    except (AttributeError, OSError):
        pass
    return None, None


def collect():
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    output = subprocess.run(
        [str(shell), "-NoProfile", "-NonInteractive", "-Command", SCRIPT],
        capture_output=True, timeout=40, check=True,
    )
    data = json.loads(output.stdout.decode("utf-8-sig"))
    data["firmware"] = boot_mode()
    data["ram_usable"], data["ram_available"] = memory_status()
    return normalize(data)
