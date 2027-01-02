"""Bilingual Tk ISO pane. All network and file work stays off the Tk thread."""
from pathlib import Path
from queue import Empty, Queue
import threading
import webbrowser
from .portable import open_browser, initial_directory
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

from . import iso
from .catalog import load_catalog, CatalogError

WORDS = {
    "fr": {
        "arch": "Architecture cible", "source": "Image", "native": "Architecture détectée : ",
        "unknown": "inconnue", "all": "Toutes", "none": "Aucune image intégrée pour cette architecture. Consultez le catalogue.",
        "website": "Source officielle", "clear": "Toutes les distributions", "manual": "Via le site officiel", "manual_verify": "Comparer SHA-256…", "digest": "Coller les 64 caractères SHA-256 publiés par la distribution.", "done_manual": "SHA-256 conforme à la valeur saisie (source non authentifiée)", "open_error": "Impossible d’ouvrir le navigateur.", "download": "Télécharger…", "verify": "Vérifier une ISO…", "cancel": "Annuler",
        "ready": "Prêt — aucune connexion avant votre action.",
        "manifest": "Lecture du fichier de sommes officiel…", "transfer": "Téléchargement",
        "verify_phase": "Vérification du fichier sur disque", "cancelling": "Annulation en cours…",
        "done": "SHA-256 conforme au fichier officiel HTTPS", "error": "Échec",
        "notice": "Intégrité SHA-256 seulement : la signature OpenPGP n’est pas vérifiée. La compatibilité du matériel n’est pas garantie. Aucune clé USB n’est écrite.",
        "confirm": "Télécharger depuis le serveur officiel ? Le transfert peut atteindre plusieurs Go.",
        "target": "Choisir un dossier de destination",
        "close": "Annuler l’opération ISO en cours puis fermer ?",
        "message": {
            "invalid_digest": "Empreinte invalide : 64 caractères hexadécimaux requis.", "cancelled": "Opération annulée.", "checksum": "Empreinte SHA-256 différente : image non validée.",
            "no_image": "Image absente de la liste de sommes officielle actuelle.",
            "exists": "Un fichier du même nom existe déjà : aucun écrasement.",
            "space": "Espace libre insuffisant.", "unsafe_url": "Redirection ou adresse non autorisée.",
            "manifest_large": "Liste de sommes trop volumineuse.", "manifest_invalid": "Liste de sommes invalide.",
            "invalid_response": "Réponse HTTP inattendue.", "size_invalid": "Taille invalide ou transfert incomplet.",
            "invalid_name": "Nom d’image incompatible avec la source choisie.", "destination": "Dossier invalide.",
            "io": "Erreur réseau ou disque. Vérifiez la connexion, les droits et le système de fichiers.",
        },
    },
    "en": {
        "arch": "Target architecture", "source": "Image", "native": "Detected architecture: ",
        "unknown": "unknown", "all": "All", "none": "No integrated image for this architecture. See the catalogue.",
        "website": "Official source", "clear": "All distributions", "manual": "Via official website", "manual_verify": "Compare SHA-256…", "digest": "Paste the 64 SHA-256 characters published by the distribution.", "done_manual": "SHA-256 matches supplied value (source not authenticated)", "open_error": "Could not open browser.", "download": "Download…", "verify": "Verify an ISO…", "cancel": "Cancel",
        "ready": "Ready — no connection until you act.",
        "manifest": "Reading official checksum file…", "transfer": "Downloading",
        "verify_phase": "Checking file on disk", "cancelling": "Cancelling…",
        "done": "SHA-256 matches the official HTTPS manifest", "error": "Failed",
        "notice": "SHA-256 integrity only: OpenPGP signature is not verified. Hardware compatibility is not guaranteed. No USB media is written.",
        "confirm": "Download from the official server? The transfer may be several GB.",
        "target": "Choose a destination folder",
        "close": "Cancel the current ISO operation and close?",
        "message": {
            "invalid_digest": "Invalid digest: 64 hexadecimal characters required.", "cancelled": "Operation cancelled.", "checksum": "SHA-256 mismatch: image not validated.",
            "no_image": "Image absent from the current official checksum list.",
            "exists": "A file with this name already exists: no overwrite.",
            "space": "Insufficient free space.", "unsafe_url": "Disallowed redirect or address.",
            "manifest_large": "Checksum list too large.", "manifest_invalid": "Invalid checksum list.",
            "invalid_response": "Unexpected HTTP response.", "size_invalid": "Invalid size or incomplete transfer.",
            "invalid_name": "Image name does not match the selected source.", "destination": "Invalid folder.",
            "io": "Network or disk error. Check connection, permissions and filesystem.",
        },
    },
}
ARCHES = ("all", "x86-64", "ARM64", "x86", "ARM32", "RISC-V 64", "PowerPC64 LE", "s390x")


class ISOPane(ttk.Frame):
    def __init__(self, parent, lang, snapshot, download_fn=iso.download, verify_fn=iso.verify):
        super().__init__(parent, padding=8)
        self.lang, self.snapshot = lang, snapshot
        self.download_fn, self.verify_fn = download_fn, verify_fn
        self.messages = Queue()
        self.cancel_event = None
        self.busy = False
        self.poll_id = None
        self.current = None
        self.last = ("ready", None)
        self.options = []
        self.entry = None
        try:
            self.entries = {e["id"]: e for e in load_catalog()["entries"]}
        except CatalogError:
            self.entries = {}
        self.native = ttk.Label(self)
        self.native.pack(anchor="w", fill="x")
        filters = ttk.Frame(self)
        filters.pack(fill="x", pady=(5, 5))
        filters.columnconfigure(1, weight=1)
        self.arch_label = ttk.Label(filters)
        self.arch_label.grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.arch = ttk.Combobox(filters, state="readonly", width=12)
        self.arch.grid(row=0, column=1, sticky="ew")
        self.arch.bind("<<ComboboxSelected>>", self.filter)
        self.source_label = ttk.Label(filters)
        self.source_label.grid(row=1, column=0, sticky="w", padx=(0, 6))
        self.source = ttk.Combobox(filters, state="readonly", width=22)
        self.source.grid(row=1, column=1, sticky="ew")
        self.source.bind("<<ComboboxSelected>>", self.on_source)
        self.clear_button = ttk.Button(filters, command=self.clear_entry)
        self.clear_button.grid(row=2, column=1, sticky="w")
        self.url = ttk.Label(self, wraplength=500)
        self.url.pack(anchor="w", fill="x")
        actions = ttk.Frame(self)
        actions.pack(fill="x", pady=6)
        self.download_button = ttk.Button(actions, command=lambda: self.choose("download"))
        self.download_button.grid(row=0, column=0, sticky="w", padx=(0, 5))
        self.verify_button = ttk.Button(actions, command=lambda: self.choose("verify"))
        self.verify_button.grid(row=0, column=1, sticky="w")
        self.cancel_button = ttk.Button(actions, command=self.cancel)
        self.website_button = ttk.Button(actions, command=self.open_website)
        self.website_button.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.manual_button = ttk.Button(actions, command=lambda: self.choose("manual"))
        self.manual_button.grid(row=1, column=1, sticky="w", pady=(4, 0))
        self.cancel_button.grid(row=2, column=0, sticky="w", pady=(4, 0))
        self.bar = ttk.Progressbar(self, mode="determinate", maximum=100)
        self.bar.pack(fill="x")
        content = ttk.Frame(self)
        content.pack(fill="both", expand=True, pady=(5, 0))
        content.columnconfigure(0, weight=1)
        content.rowconfigure(0, weight=1)
        style = ttk.Style(self)
        self.detail = tk.Text(content, wrap="word", font="TkDefaultFont", width=1, height=2,
                              foreground=style.lookup("TLabel", "foreground") or "#222222",
                              background=style.lookup("TFrame", "background") or "#ffffff", state="disabled")
        scrollbar = ttk.Scrollbar(content, orient="vertical", command=self.detail.yview)
        self.detail.configure(yscrollcommand=scrollbar.set)
        self.detail.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.bind("<Configure>", lambda e: self.url.configure(wraplength=max(180, e.width - 25)))
        self.set_language(lang)

    def set_language(self, lang):
        previous = max(0, self.arch.current())
        self.lang = lang
        w = WORDS[lang]
        self.arch_label.configure(text=w["arch"])
        self.source_label.configure(text=w["source"])
        self.arch.configure(values=(w["all"], *ARCHES[1:]))
        self.arch.current(previous)
        self.download_button.configure(text=w["download"])
        self.verify_button.configure(text=w["verify"])
        self.cancel_button.configure(text=w["cancel"])
        self.website_button.configure(text=w["website"])
        self.manual_button.configure(text=w["manual_verify"])
        self.clear_button.configure(text=w["clear"])
        self.filter()
        self.render()

    def update_native(self):
        data = self.snapshot()
        self.native.configure(text=WORDS[self.lang]["native"] + str(
            (data or {}).get("native") or WORDS[self.lang]["unknown"]))

    def select_entry(self, entry, arch=None):
        if self.busy:
            return False
        self.entry = entry
        self.arch.current(ARCHES.index(arch) if arch in ARCHES else 0)
        self.filter()
        return True

    def clear_entry(self):
        if not self.busy:
            self.entry = None
            self.arch.current(0)
            self.filter()

    def official_entry(self):
        return self.entry or (self.entries.get(self.current.catalog_id) if self.current else None)

    def open_website(self):
        entry = self.official_entry()
        if self.busy or not entry:
            return
        try:
            if not open_browser(entry["official_url"], fallback=webbrowser.open):
                raise OSError("Browser unavailable")
        except (OSError, webbrowser.Error):
            messagebox.showerror("TuxAdvisor", WORDS[self.lang]["open_error"], parent=self)

    def filter(self, _event=None):
        arch = ARCHES[max(0, self.arch.current())]
        old = self.current
        self.options = [s for s in iso.ALL_SOURCES if (arch == "all" or s.arch == arch)
                        and (self.entry is None or s.catalog_id == self.entry["id"])]
        self.source.configure(values=[f"{s.name} — {s.arch}" + (f" — {WORDS[self.lang]['manual']}" if s.manual else "")
                                      for s in self.options])
        if self.options:
            self.source.current(self.options.index(old) if old in self.options else 0)
        else:
            self.source.set("")
        self.on_source()

    def on_source(self, _event=None):
        i = self.source.current()
        self.current = self.options[i] if 0 <= i < len(self.options) else None
        w = WORDS[self.lang]
        if self.current and not self.current.manual:
            text = self.current.directory
        elif self.official_entry():
            text = self.official_entry()["name"] + " — " + w["manual"] + "\n" + self.official_entry()["official_url"]
        else:
            text = w["none"]
        self.url.configure(text=text)
        self.controls()

    def controls(self):
        self.arch.configure(state="disabled" if self.busy else "readonly")
        self.source.configure(state="disabled" if self.busy or not self.options else "readonly")
        active = "normal" if not self.busy and self.current and not self.current.manual else "disabled"
        self.website_button.configure(state="normal" if not self.busy and self.official_entry() else "disabled")
        self.clear_button.configure(state="normal" if not self.busy and self.entry else "disabled")
        self.manual_button.configure(state="disabled" if self.busy else "normal")
        self.download_button.configure(state=active)
        self.verify_button.configure(state=active)
        self.cancel_button.configure(state="normal" if self.busy and not self.cancel_event.is_set() else "disabled")

    def choose(self, operation):
        if self.busy or (operation != "manual" and (not self.current or self.current.manual)):
            return
        w = WORDS[self.lang]
        if operation == "manual":
            target = filedialog.askopenfilename(parent=self, filetypes=[("ISO", "*.iso")], **initial_directory("ISO"))
            if not target:
                return
            digest = simpledialog.askstring("SHA-256", w["digest"], parent=self)
            if digest is not None:
                self.start(operation, (Path(target), digest.strip()))
            return
        if operation == "download":
            target = filedialog.askdirectory(parent=self, title=w["target"], mustexist=True, **initial_directory("ISO"))
            if not target or not messagebox.askyesno("TuxAdvisor", w["confirm"] + "\n" + self.current.directory, parent=self):
                return
        else:
            target = filedialog.askopenfilename(parent=self, filetypes=[("ISO", "*.iso")], **initial_directory("ISO"))
            if not target:
                return
        self.start(operation, Path(target))

    def start(self, operation, target):
        if self.busy or (operation != "manual" and (self.current is None or self.current.manual)):
            return
        self.busy = True
        self.cancel_event = threading.Event()
        self.last = ("progress", iso.Progress("verify" if operation == "manual" else "manifest"))
        self.controls()
        self.render()
        fn = self.download_fn if operation == "download" else self.verify_fn
        source, cancel = self.current, self.cancel_event
        def worker():
            try:
                progress = lambda p: self.messages.put(("progress", p))
                if operation == "manual":
                    result = iso.verify_digest(*target, cancel=cancel, progress=progress)
                else:
                    result = fn(source, target, cancel=cancel, progress=progress)
                self.messages.put(("done_manual" if operation == "manual" else "done", result))
            except iso.ISOError as exc:
                self.messages.put(("error", exc.code))
            except Exception:
                self.messages.put(("error", "io"))
        threading.Thread(target=worker, daemon=False).start()
        self.poll_id = self.after(80, self.poll)

    def cancel(self):
        if self.busy:
            self.cancel_event.set()
            self.controls()
            self.render()

    def poll(self):
        self.poll_id = None
        try:
            while True:
                self.last = self.messages.get_nowait()
                if self.last[0] != "progress":
                    self.busy = False
        except Empty:
            pass
        self.controls()
        self.render()
        if self.busy:
            self.poll_id = self.after(80, self.poll)

    def render(self):
        w = WORDS[self.lang]
        self.update_native()
        kind, payload = self.last
        if kind == "progress":
            p = payload
            line = w["manifest"] if p.phase == "manifest" else w["transfer" if p.phase == "transfer" else "verify_phase"]
            if p.phase != "manifest":
                line += f"\n{p.received / 2**20:.1f} MiB"
                if p.total:
                    line += f" / {p.total / 2**20:.1f} MiB — {p.received / p.total * 100:.1f}%"
                line += f" — {p.rate / 2**20:.1f} MiB/s"
            self.bar.configure(value=min(100, 100*p.received/p.total) if p.total else 0)
            if self.busy and self.cancel_event.is_set():
                line = w["cancelling"]
        elif kind in ("done", "done_manual"):
            self.bar.configure(value=100)
            line = f'{w[kind]}\n{payload.path}\nSHA-256: {payload.sha256}'
        elif kind == "error":
            self.bar.configure(value=0)
            line = w["message"].get(payload, w["message"]["io"])
        else:
            self.bar.configure(value=0)
            line = w["ready"]
        self.detail.configure(state="normal")
        self.detail.delete("1.0", "end")
        self.detail.insert("1.0", line + "\n\n" + w["notice"])
        self.detail.configure(state="disabled")
