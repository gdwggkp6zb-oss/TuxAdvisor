"""Small, optional Tk desktop interface. Tk is imported only for --gui."""
import platform
from queue import Empty, Queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, font as tkfont
from .gui_layout import row_height
from .catalog_gui import CatalogPane
from .recommend_gui import RecommendPane
from .upgrades_gui import UpgradePane
from .iso_gui import ISOPane, WORDS as ISO_WORDS
from . import __version__
from .hardware import runtime
from .inventory import collect
from .presentation import sections, report
from .export import save
from .portable import initial_directory

COPY = {
    "fr": dict(subtitle="Inventaire matériel et catalogue Linux", hardware_tab="Matériel", catalog_tab="Distributions Linux", scan="Analyser le matériel",
               scanning="Analyse en cours…", ready="Prêt à analyser", done="Analyse terminée",
               failed="Échec de l’analyse", json="Exporter JSON", txt="Exporter TXT",
               about="Les données restent sur cet ordinateur. Relisez le rapport avant de le partager.",
               hint="ARM64 : la compatibilité Linux doit être vérifiée pour le modèle exact.",
               component="Composant", value="Valeur", saved="Rapport enregistré",
               export_error="Impossible d’enregistrer le rapport", file="Rapport TuxAdvisor",
               empty="Lancez l’analyse pour afficher le matériel.",
               memory="La RAM disponible varie avec l’utilisation. Une valeur inconnue n’est pas estimée."),
    "en": dict(subtitle="Hardware inventory and Linux catalog", hardware_tab="Hardware", catalog_tab="Linux distributions", scan="Scan hardware",
               scanning="Scanning…", ready="Ready to scan", done="Scan complete",
               failed="Scan failed", json="Export JSON", txt="Export TXT",
               about="Data stays on this computer. Review the report before sharing it.",
               hint="ARM64: Linux compatibility must be checked for the exact device.",
               component="Component", value="Value", saved="Report saved",
               export_error="Could not save report", file="TuxAdvisor report",
               empty="Scan to display hardware information.",
               memory="Available RAM varies with use. Unknown values are not estimated."),
}


class InventoryWindow:
    def __init__(self, root, lang="fr", collector=collect):
        self.root, self.lang, self.collector = root, lang, collector
        self.snapshot = None
        self.state = "ready"
        self.results = Queue()
        self.closed = False
        self.closing = False
        self.poll_id = None
        root.title(f"TuxAdvisor Community {__version__}")
        root.minsize(650, 400)
        width = min(1000, max(650, root.winfo_screenwidth() - 50))
        height = min(680, max(400, root.winfo_screenheight() - 80))
        root.geometry(f"{width}x{height}")
        root.protocol("WM_DELETE_WINDOW", self.close)

        outer = ttk.Frame(root, padding=16)
        outer.pack(fill="both", expand=True)
        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 14))
        left = ttk.Frame(header)
        left.pack(side="left", fill="x", expand=True)
        ttk.Label(left, text="TuxAdvisor", font=("TkDefaultFont", 20, "bold")).pack(anchor="w")
        self.subtitle = ttk.Label(left)
        self.subtitle.pack(anchor="w")
        right = ttk.Frame(header)
        right.pack(side="right")
        ttk.Label(right, text=f"Community · {__version__}").pack(anchor="e", pady=(0, 5))
        self.language = ttk.Combobox(right, state="readonly", width=12, values=("Français", "English"))
        self.language.current(0 if lang == "fr" else 1)
        self.language.pack(anchor="e")
        self.language.bind("<<ComboboxSelected>>", self.change_language)

        self.notebook = ttk.Notebook(outer)
        self.notebook.pack(fill="both",expand=True)
        hardware = ttk.Frame(self.notebook,padding=8)
        self.catalog = CatalogPane(self.notebook,lang,self.open_iso)
        self.notebook.add(hardware,text=COPY[lang]["hardware_tab"])
        self.notebook.add(self.catalog,text=COPY[lang]["catalog_tab"])

        self.recommendations = RecommendPane(self.notebook, lang, lambda: self.snapshot[0] if self.snapshot else None, self.open_iso)
        self.notebook.add(self.recommendations, text="Recommandations" if lang=="fr" else "Recommendations")

        self.upgrades = UpgradePane(self.notebook, lang, lambda: self.snapshot[0] if self.snapshot else None)
        self.notebook.add(self.upgrades, text="Optimisations" if lang=="fr" else "Upgrades")

        self.iso = ISOPane(self.notebook, lang, lambda: self.snapshot[0] if self.snapshot else None)
        self.notebook.add(self.iso, text="ISO")

        actions = ttk.Frame(hardware)
        actions.pack(fill="x", pady=(0, 12))
        self.scan_button = ttk.Button(actions, command=self.scan)
        self.scan_button.pack(side="left", padx=(0, 8))
        self.json_button = ttk.Button(actions, command=lambda: self.export(".json"))
        self.json_button.pack(side="left", padx=(0, 8))
        self.txt_button = ttk.Button(actions, command=lambda: self.export(".txt"))
        self.txt_button.pack(side="left")
        self.progress = ttk.Progressbar(actions, mode="indeterminate", length=65)
        self.progress.pack(side="right", padx=(8, 0))

        content = ttk.Frame(hardware)
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1)
        content.rowconfigure(0, weight=1)
        # Native themes may use a fixed, undersized row height when the desktop
        # increases font size/DPI. Give the inventory its own measured style.
        self.tree_style = ttk.Style(root)
        self.tree_font = tkfont.nametofont("TkDefaultFont", root=root)
        self.section_font = self.tree_font.copy()
        self.section_font.configure(weight="bold")
        self.update_tree_style()
        self.tree = ttk.Treeview(content, columns=("value",), selectmode="browse",
                                 show="tree headings", style="Inventory.Treeview")
        self.tree.tag_configure("section", font=self.section_font)
        self.tree.column("#0", width=270, minwidth=205, stretch=False)
        self.tree.column("value", width=660, minwidth=380, stretch=True)
        self.tree.grid(row=0, column=0, sticky="nsew")
        y = ttk.Scrollbar(content, orient="vertical", command=self.tree.yview)
        x = ttk.Scrollbar(content, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=y.set, xscrollcommand=x.set)
        y.grid(row=0, column=1, sticky="ns")
        x.grid(row=1, column=0, sticky="ew")

        self.memory_note = ttk.Label(hardware, wraplength=560, justify="left")
        self.memory_note.pack(anchor="w", fill="x", pady=(10, 4))
        self.arm_note = ttk.Label(hardware, wraplength=560, justify="left")
        self.separator = ttk.Separator(hardware)
        self.separator.pack(fill="x", pady=6)
        self.status = ttk.Label(hardware)
        self.status.pack(anchor="w")
        self.about = ttk.Label(hardware, wraplength=560, justify="left")
        self.about.pack(anchor="w", fill="x", pady=(4, 0))
        hardware.bind("<Configure>", self.resize_notes)
        self.render()

    def open_iso(self, entry, architecture=None):
        native = self.snapshot[0].get("native") if self.snapshot else None
        self.iso.select_entry(entry, architecture or native)
        self.notebook.select(self.iso)

    def update_tree_style(self):
        # Both regular values and bold category labels must fit, including
        # ascenders/descenders and padding. Tk font metrics are in pixels.
        regular = self.tree_font.metrics("linespace")
        bold = self.section_font.metrics("linespace")
        self.tree_style.configure("Inventory.Treeview", font=self.tree_font,
                                  rowheight=row_height(regular, bold))
        self.tree_style.configure("Inventory.Treeview.Heading", font=self.section_font)

    def resize_notes(self, event):
        for label in (self.memory_note, self.arm_note, self.about):
            label.configure(wraplength=max(200, event.width - 35))

    def change_language(self, _event=None):
        self.lang = "fr" if self.language.current() == 0 else "en"
        self.notebook.tab(0,text=COPY[self.lang]["hardware_tab"])
        self.notebook.tab(1,text=COPY[self.lang]["catalog_tab"])
        self.catalog.set_language(self.lang)
        self.notebook.tab(2,text="Recommandations" if self.lang=="fr" else "Recommendations")
        self.recommendations.set_language(self.lang)
        self.notebook.tab(3, text="Optimisations" if self.lang=="fr" else "Upgrades")
        self.upgrades.set_language(self.lang)
        self.iso.set_language(self.lang)
        self.render()

    def render(self):
        self.update_tree_style()
        self.iso.update_native()
        words = COPY[self.lang]
        self.subtitle.configure(text=words["subtitle"])
        self.scan_button.configure(text=words["scan"], state="disabled" if self.state == "scanning" else "normal")
        export_state = "normal" if self.snapshot and self.state != "scanning" else "disabled"
        self.json_button.configure(text=words["json"], state=export_state)
        self.txt_button.configure(text=words["txt"], state=export_state)
        self.status.configure(text=words[self.state])
        self.about.configure(text=words["about"])
        self.memory_note.configure(text=words["memory"] if self.snapshot else "")
        if self.snapshot and self.snapshot[0].get("native") == "ARM64":
            self.arm_note.configure(text=words["hint"])
            self.arm_note.pack(anchor="w", fill="x", before=self.separator)
        else:
            self.arm_note.pack_forget()
        self.tree.heading("#0", text=words["component"], anchor="w")
        self.tree.heading("value", text=words["value"], anchor="w")
        self.tree.delete(*self.tree.get_children())
        if self.snapshot:
            data, _system, python_arch = self.snapshot
            groups = sections(data, self.lang, python_arch)
            # Adjust the minimum column widths to the actual text. The existing
            # horizontal scrollbar remains usable on small laptop displays.
            label_width = max([self.section_font.measure(words["component"])] +
                              [self.section_font.measure(title) + 22 for title, _ in groups] +
                              [self.tree_font.measure(label) + 40 for _, items in groups for label, _ in items])
            value_width = max([self.section_font.measure(words["value"])] +
                              [self.tree_font.measure(value) for _, items in groups for _, value in items])
            self.tree.column("#0", minwidth=max(205, label_width + 16),
                             width=max(245, label_width + 16))
            self.tree.column("value", minwidth=max(380, value_width + 24),
                             width=max(500, value_width + 24))
            for title, items in groups:
                parent = self.tree.insert("", "end", text=title, open=True, tags=("section",))
                for label, value in items:
                    self.tree.insert(parent, "end", text=label, values=(value,))
        elif self.state != "scanning":
            self.tree.insert("", "end", text=words["empty"])

    def scan(self):
        if self.state == "scanning" or self.closed:
            return
        self.snapshot = None
        self.recommendations.invalidate()
        self.upgrades.refresh()
        self.state = "scanning"
        self.render()
        self.progress.start(12)
        # No Tk calls in the worker; deliver the result via the queue.
        threading.Thread(target=self.worker, daemon=True).start()
        self.poll_id = self.root.after(70, self.poll)

    def worker(self):
        try:
            system = platform.system()
            result = self.collector(system)
            self.results.put(("done", (result, system, runtime())))
        except Exception as error:
            self.results.put(("failed", type(error).__name__))

    def poll(self):
        self.poll_id = None
        if self.closed:
            return
        try:
            status, result = self.results.get_nowait()
        except Empty:
            self.poll_id = self.root.after(70, self.poll)
            return
        self.progress.stop()
        self.state = status
        if status == "done":
            self.snapshot = result
        self.recommendations.invalidate()
        self.upgrades.refresh()
        self.render()
        if status == "failed":
            messagebox.showerror("TuxAdvisor", f'{COPY[self.lang]["failed"]}: {result}', parent=self.root)

    def export(self, suffix):
        if not self.snapshot or self.state == "scanning":
            return
        words = COPY[self.lang]
        path = filedialog.asksaveasfilename(parent=self.root,
            title=words["file"], initialfile=f"TuxAdvisor-{__version__}{suffix}",
            defaultextension=suffix, filetypes=[(suffix.upper()[1:], "*" + suffix)], **initial_directory("Rapports"))
        if not path:
            return
        data, system, python_arch = self.snapshot
        try:
            if not path.lower().endswith(suffix):
                raise ValueError(f"{suffix} required")
            save(path, data, system, python_arch, report(data, self.lang, python_arch))
            messagebox.showinfo("TuxAdvisor", words["saved"], parent=self.root)
        except (OSError, ValueError, TypeError) as error:
            messagebox.showerror("TuxAdvisor", f'{words["export_error"]}: {error}', parent=self.root)

    def close(self):
        if self.iso.busy:
            if not self.closing:
                if not messagebox.askyesno("TuxAdvisor", ISO_WORDS[self.lang]["close"], parent=self.root):
                    return
                self.closing = True
                self.iso.cancel()
            self.root.after(100, self.close)
            return
        self.closed = True
        if self.poll_id is not None:
            self.root.after_cancel(self.poll_id)
        self.progress.stop()
        self.root.destroy()


def launch(lang="fr"):
    root = tk.Tk()
    InventoryWindow(root, lang)
    root.mainloop()
    return 0
