"""Read selected CIM properties in one Windows PowerShell process."""
import ctypes
import json
import subprocess
from pathlib import Path
import os

SCRIPT = r"""
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$ErrorActionPreference = 'Stop'
function Read-Devices($class, $fields) {
    try {
        Get-CimInstance -ClassName $class -Property $fields -OperationTimeoutSec 5 |
            Select-Object -Property $fields
    } catch { return }
}
[ordered]@{
    cpu = @(Read-Devices Win32_Processor @('Name'))
    memory = @(Read-Devices Win32_PhysicalMemory @('Capacity'))
    gpu = @(Read-Devices Win32_VideoController @('Name'))
    disks = @(Read-Devices Win32_DiskDrive @('Model','Size'))
    board = @(Read-Devices Win32_BaseBoard @('Manufacturer','Product'))
} | ConvertTo-Json -Depth 4 -Compress
"""


def normalize(data):
    modules = [int(item.get("Capacity") or 0) for item in data["memory"]]
    return {
        "cpu": [item["Name"] for item in data["cpu"]],
        "ram": sum(modules) if modules and all(modules) else None,
        "gpu": [item["Name"] for item in data["gpu"]],
        "disks": [(d["Model"], int(d["Size"] or 0)) for d in data["disks"]],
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


def collect():
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    output = subprocess.run(
        [str(shell), "-NoProfile", "-NonInteractive", "-Command", SCRIPT],
        capture_output=True, timeout=40, check=True,
    )
    data = json.loads(output.stdout.decode("utf-8-sig"))
    data["firmware"] = boot_mode()
    return normalize(data)
