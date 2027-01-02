"""Entry point for the frozen executable: GUI by default, CLI still available."""
import json
import sys


def main():
    if sys.stdout is not None and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--self-test"]:
        import tkinter as tk
        from tuxadvisor import __version__
        from tuxadvisor.catalog import load_catalog
        from tuxadvisor.gui import InventoryWindow
        from tuxadvisor.hardware import runtime
        from tuxadvisor.iso import ALL_SOURCES
        import ssl
        root = tk.Tk()
        try:
            window = InventoryWindow(root)
            root.update_idletasks()
            assert len(window.notebook.tabs()) == 5
            assert len(load_catalog()["entries"]) == 14
            assert len({s.catalog_id for s in ALL_SOURCES}) == 14
            assert ssl.create_default_context().cert_store_stats()["x509_ca"] > 0
            print(json.dumps({"version": __version__, "frozen": bool(getattr(sys, "frozen", False)),
                              "architecture": runtime(), "gui": True, "catalogue": 14}))
        finally:
            root.destroy()
        return 0
    from tuxadvisor.__main__ import main as app
    return app(sys.argv[1:] or ["--gui"])


if __name__ == "__main__":
    sys.exit(main())
