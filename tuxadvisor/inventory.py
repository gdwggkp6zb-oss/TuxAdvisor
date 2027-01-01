"""One platform-neutral collection entry point for the CLI and desktop UI."""
import platform


class UnsupportedSystem(Exception):
    pass


def collect(system=None):
    system = system or platform.system()
    if system == "Windows":
        from .detection.windows import collect as detect
    elif system == "Linux":
        from .detection.linux import collect as detect
    else:
        raise UnsupportedSystem(system)
    return detect()
