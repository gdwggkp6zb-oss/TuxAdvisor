"""Read selected CIM properties in one Windows PowerShell process."""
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
$mode = $null
try {
    $type = (Get-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control' -Name PEFirmwareType).PEFirmwareType
    if ($type -eq 1) { $mode = 'BIOS' }
    if ($type -eq 2) { $mode = 'UEFI' }
} catch {}
[ordered]@{
    cpu = @(Read-Devices Win32_Processor @('Name'))
    memory = @(Read-Devices Win32_PhysicalMemory @('Capacity'))
    gpu = @(Read-Devices Win32_VideoController @('Name'))
    disks = @(Read-Devices Win32_DiskDrive @('Model','Size'))
    board = @(Read-Devices Win32_BaseBoard @('Manufacturer','Product'))
    firmware = $mode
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


def collect():
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    output = subprocess.run(
        [str(shell), "-NoProfile", "-NonInteractive", "-Command", SCRIPT],
        capture_output=True, timeout=40, check=True,
    )
    return normalize(json.loads(output.stdout.decode("utf-8-sig")))
