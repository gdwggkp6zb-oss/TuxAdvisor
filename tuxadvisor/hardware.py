"""Common display helpers. Architecture alone never implies OS compatibility."""
import platform
import re
import subprocess
from .portable import system_env


def arch(value):
    key = (value or '').lower()
    if key in ('amd64', 'x86_64', 'x64'):
        return 'x86-64'
    if re.fullmatch('i[3-6]86|x86', key):
        return 'x86'
    if key in ('aarch64', 'arm64', 'arm64ec'):
        return 'ARM64'
    if key.startswith('arm'):
        return 'ARM32'
    return {'riscv64': 'RISC-V 64', 'loongarch64': 'LoongArch64',
            'ppc64le': 'PowerPC64 LE', 'ppc64': 'PowerPC64 BE',
            'ppc': 'PowerPC', 's390x': 's390x'}.get(key, value)


def runtime():
    import sysconfig
    tag = sysconfig.get_platform()
    if tag.startswith('win'):
        return arch({'win32': 'x86'}.get(tag, tag.removeprefix('win-')))
    import struct
    machine = arch(platform.machine())
    if struct.calcsize('P') == 4:
        return {'x86-64': 'x86', 'ARM64': 'ARM32'}.get(machine, machine)
    return machine


def clean(value):
    return ' '.join(re.sub(r'\((?:R|TM)\)|[®™]', '', value or '').split())


def command(*args):
    try:
        return subprocess.check_output(args, timeout=4, stderr=subprocess.DEVNULL,
                                       text=True, errors='replace', env=system_env()).strip()
    except (OSError, subprocess.SubprocessError):
        return ''


def gpu_label(name, memory=None, integrated=None):
    name = clean(name)
    if integrated is None:
        if re.search(r'GeForce (RTX|GTX)', name, re.I):
            integrated = False
        elif 'Adreno' in name or name == 'AMD Radeon Graphics':
            integrated = True
    parts = [] if integrated is None else ['iGPU' if integrated else 'dGPU']
    if memory and integrated is not True:
        parts.append(f'{memory / 2**30:.1f} GiB VRAM')
    return name + (' [' + ', '.join(parts) + ']' if parts else '')


def disk_label(name, bus, media):
    return ' · '.join(filter(None, (clean(name), bus, media)))
