"""Scrollable, font-aware hardware advice pane; no separate system scan."""
import tkinter as tk
from tkinter import ttk, font as tkfont
from .recommend import USES
from .upgrades import USAGE_LABELS, assess, format_assessment

WORDS = {
    "fr": {"profile": "Usage prévu", "waiting": "Lancez l’analyse dans l’onglet Matériel pour afficher les pistes d’amélioration."},
    "en": {"profile": "Intended use", "waiting": "Run a scan in the Hardware tab to see upgrade guidance."},
}


class UpgradePane(ttk.Frame):
    def __init__(self, parent, lang, snapshot):
        super().__init__(parent, padding=8)
        self.lang, self.snapshot = lang, snapshot
        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", pady=(0, 8))
        self.label = ttk.Label(toolbar)
        self.label.pack(side="left", padx=(0, 8))
        self.profile = ttk.Combobox(toolbar, state="readonly", width=18)
        self.profile.pack(side="left")
        self.profile.bind("<<ComboboxSelected>>", self.refresh)
        content = ttk.Frame(self)
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1)
        content.rowconfigure(0, weight=1)
        # Match the actual desktop font and theme, and wrap instead of fixed rows.
        style = ttk.Style(self)
        fg = style.lookup("TLabel", "foreground") or "#222222"
        bg = style.lookup("TFrame", "background") or "#ffffff"
        self.detail = tk.Text(content, wrap="word", font=tkfont.nametofont("TkDefaultFont", root=self),
                              padx=10, pady=8, borderwidth=0, highlightthickness=0,
                              foreground=fg, background=bg, state="disabled", width=1, height=1)
        scrollbar = ttk.Scrollbar(content, orient="vertical", command=self.detail.yview)
        self.detail.configure(yscrollcommand=scrollbar.set)
        self.detail.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.set_language(lang)

    def set_language(self, lang):
        selected = max(0, self.profile.current())
        self.lang = lang
        self.label.configure(text=WORDS[lang]["profile"])
        self.profile.configure(values=[USAGE_LABELS[lang][u] for u in USES])
        self.profile.current(selected)
        self.refresh()

    def refresh(self, _event=None):
        data = self.snapshot()
        text = (WORDS[self.lang]["waiting"] if data is None else
                format_assessment(assess(data, USES[max(0, self.profile.current())]), self.lang))
        self.detail.configure(state="normal")
        self.detail.delete("1.0", "end")
        self.detail.insert("1.0", text)
        self.detail.configure(state="disabled")
