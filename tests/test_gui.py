"""Desktop smoke test; skipped if no Tk or active display is available."""
import os
import time
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch

class GuiSmokeTest(unittest.TestCase):
    def test_scan_language_export_and_close(self):
        try:
            import tkinter as tk
            from tkinter import font as tkfont
            from tuxadvisor.gui import InventoryWindow
        except ImportError as error:
            if os.environ.get("TUXADVISOR_REQUIRE_GUI") == "1":
                self.fail(f"No Tk: {error}")
            self.skipTest(f"No Tk: {error}")
        try:
            root = tk.Tk()
        except tk.TclError as error:
            if os.environ.get("TUXADVISOR_REQUIRE_GUI") == "1":
                self.fail(f"No graphical session: {error}")
            self.skipTest(f"No graphical session: {error}")
        def cleanup():
            try:
                root.destroy()
            except tk.TclError:
                pass
        self.addCleanup(cleanup)
        # Reproduce enlarged Linux desktop fonts (independent of platform).
        tkfont.nametofont("TkDefaultFont", root=root).configure(size=24)
        win = InventoryWindow(root, collector=lambda _: {"native":"x86-64","ram_usable":32<<30,"gpu":["Test GPU"]})
        self.assertEqual(str(win.json_button.cget("state")), "disabled")
        self.assertIn("Lancez", win.upgrades.detail.get("1.0", "end"))
        win.scan()
        deadline = time.monotonic() + 5
        while win.state == "scanning" and time.monotonic() < deadline:
            root.update()
            time.sleep(.02)
        self.assertEqual(win.state, "done")
        root.update_idletasks()
        section = win.tree.get_children()[0]
        child = win.tree.get_children(section)[0]
        # Check the measured on-screen row geometry, not only style settings.
        minimum_height = max(win.tree_font.metrics("linespace"), win.section_font.metrics("linespace")) + 6
        for item in (section, child):
            win.tree.see(item)
            root.update_idletasks()
            bounds = win.tree.bbox(item)
            self.assertTrue(bounds, "Expected visible row")
            self.assertGreaterEqual(bounds[3], minimum_height, "Font may be clipped")
        self.assertEqual(str(win.json_button.cget("state")), "normal")
        win.language.current(1)
        win.change_language()
        self.assertEqual(win.scan_button.cget("text"), "Scan hardware")
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            with patch("tuxadvisor.gui.filedialog.asksaveasfilename", return_value=str(path)), patch("tuxadvisor.gui.messagebox.showinfo"):
                win.export(".json")
            self.assertIn("Test GPU", path.read_text())
        # Browse without a new scan, retain the previous report, and exercise
        # row geometry in the second tab with the same enlarged system font.
        win.notebook.select(win.catalog)
        root.update_idletasks()
        cat=win.catalog
        self.assertEqual(len(cat.tree.get_children()),14)
        cat.filters["arch"].current(cat.choices["arch"].index("x86"))
        cat.refresh()
        self.assertEqual(set(cat.tree.get_children()),{"antix-26.1","opensuse-tumbleweed"})
        first=cat.tree.get_children()[0]
        cat.tree.see(first)
        root.update_idletasks()
        bounds=cat.tree.bbox(first)
        self.assertTrue(bounds,"Expected visible catalog row")
        self.assertGreaterEqual(bounds[3],cat.font.metrics("linespace")+6)
        cat.search.set("not-a-distribution")
        self.assertFalse(cat.tree.get_children())
        self.assertEqual(str(cat.details.cget("state")),"disabled")
        cat.reset()
        self.assertEqual(len(cat.tree.get_children()),14)
        self.assertEqual(win.state,"done")
        self.assertIsNotNone(win.snapshot)
        with patch("tuxadvisor.catalog_gui.webbrowser.open",return_value=True) as browser:
            cat.open_website()
            browser.assert_called_once()
            self.assertTrue(browser.call_args.args[0].startswith("https://"))
        # Verify the detail window opens with readable, scrollable content.
        cat.open_details()
        root.update_idletasks()
        details=[w for w in cat.winfo_children() if isinstance(w,tk.Toplevel)]
        self.assertTrue(details)
        for dialog in details: dialog.destroy()
        win.notebook.select(win.recommendations)
        win.recommendations.refresh()
        root.update_idletasks()
        self.assertEqual(len(win.recommendations.tree.get_children()),14)
        self.assertIn('Check',win.recommendations.detail.get('1.0','end'))
        # Upgrade advice uses the same scan, wraps long text, and translates
        # while retaining the selected profile.
        win.notebook.select(win.upgrades)
        win.upgrades.profile.current(1)
        win.upgrades.refresh()
        root.update_idletasks()
        self.assertIn("16 GiB", win.upgrades.detail.get("1.0", "end"))
        self.assertEqual(str(win.upgrades.detail.cget("wrap")), "word")
        win.language.current(0)
        win.change_language()
        self.assertEqual(win.upgrades.profile.current(), 1)
        self.assertIn("Mémoire", win.upgrades.detail.get("1.0", "end"))
        win.scan()
        self.assertIn("Lancez", win.upgrades.detail.get("1.0", "end"))
        deadline = time.monotonic() + 5
        while win.state == "scanning" and time.monotonic() < deadline:
            root.update()
            time.sleep(.02)
        self.assertEqual(win.state, "done")
        self.assertIn("Mémoire", win.upgrades.detail.get("1.0", "end"))
        # Exercise the ISO tab without Internet or multi-GB downloads.
        import threading
        from tuxadvisor.iso import Progress, Result, ISOError
        pane = win.iso
        win.notebook.select(pane)
        self.assertIn("x86-64", pane.native.cget("text"))
        pane.arch.current(3)  # legacy x86
        pane.filter()
        self.assertEqual({s.catalog_id for s in pane.options}, {"antix-26.1","opensuse-tumbleweed"})
        self.assertEqual(str(pane.download_button.cget("state")), "normal")
        pane.arch.current(2)  # ARM64
        pane.filter()
        self.assertEqual({source.arch for source in pane.options}, {"ARM64"})
        pane.arch.current(1)  # x86-64
        pane.filter()
        self.assertEqual(len({s.catalog_id for s in pane.options}), 14)
        # Deep links from catalogue and recommendations never start network work.
        cat.tree.selection_set("bazzite")
        cat.open_iso()
        self.assertEqual(win.notebook.select(), str(pane))
        self.assertEqual(pane.current.catalog_id, "bazzite")
        self.assertEqual(str(pane.download_button.cget("state")), "disabled")
        with patch("tuxadvisor.iso_gui.webbrowser.open", return_value=True) as browser:
            pane.open_website()
            browser.assert_called_once_with("https://bazzite.gg/")
        pane.clear_entry()
        win.recommendations.refresh()
        chosen = next((i for i,r in enumerate(win.recommendations.results) if r["score"] is not None))
        win.recommendations.tree.selection_set(str(chosen))
        win.recommendations.show_detail()
        win.recommendations.open_iso()
        self.assertEqual(pane.entry["id"], win.recommendations.results[chosen]["entry"]["id"])
        self.assertEqual(pane.arch.current(), 1)
        pane.clear_entry()
        pane.arch.current(1)
        pane.filter()
        pane.source.current(next(i for i,s in enumerate(pane.options) if s.id == "ubuntu-amd64"))
        pane.on_source()
        self.assertEqual(pane.current.catalog_id, "ubuntu-26.04")
        def wait_iso():
            deadline = time.monotonic() + 5
            while pane.busy and time.monotonic() < deadline:
                root.update()
                time.sleep(.02)
            self.assertFalse(pane.busy)
        def synthetic_download(source, target, cancel, progress):
            progress(Progress("transfer", 100, 100, 100))
            progress(Progress("verify", 100, 100, 100))
            return Result(Path(target) / "fixture.iso", "f"*64, 100)
        with TemporaryDirectory() as tmp:
            pane.download_fn = synthetic_download
            pane.start("download", tmp)
            wait_iso()
            self.assertIn("SHA-256 conforme", pane.detail.get("1.0", "end"))
            self.assertEqual(float(pane.bar.cget("value")), 100)
            win.language.current(1)
            win.change_language()
            self.assertIn("SHA-256 matches", pane.detail.get("1.0", "end"))
            self.assertEqual(pane.arch.current(), 1)
            def cancellable(source, target, cancel, progress):
                if not cancel.wait(3):
                    raise AssertionError("Cancellation not requested")
                raise ISOError("cancelled")
            pane.download_fn = cancellable
            pane.start("download", tmp)
            pane.cancel()
            wait_iso()
            self.assertIn("Operation cancelled", pane.detail.get("1.0", "end"))
            self.assertEqual(str(pane.download_button.cget("state")), "normal")
        # Check the close path; cleanup also handles earlier failures.
        win.close()
