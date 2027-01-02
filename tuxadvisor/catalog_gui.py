"""Catalog browsing UI; all network actions require an explicit button press."""
import tkinter as tk
from tkinter import ttk, font as tkfont, messagebox
import webbrowser
from .portable import open_browser, initial_directory

from .catalog import (ARCHITECTURES, CHANNELS, CatalogError, compact_list, display_desktop,
                      entry_text, filter_entries, freshness_text, load_catalog,
                      support_state)
from .gui_layout import row_height


WORDS={
    "fr":dict(search="Rechercher",arch="Architecture",desktop="Bureau",channel="Cycle",
              all="Tous",reset="Réinitialiser",details="Fiche détaillée",website="Site officiel",
              name="Distribution / édition",version="Version",support="Maintenance",
              count="résultat(s)",none="Aucun résultat",error="Catalogue indisponible",
              disclaimer="Catalogue informatif : architecture disponible ≠ compatibilité garantie.",
              close="Fermer",published="Date publiée",extended="LTS à vérifier",past="À actualiser",
              policy="À vérifier",open_error="Impossible d’ouvrir le navigateur."),
    "en":dict(search="Search",arch="Architecture",desktop="Desktop",channel="Release model",
              all="All",reset="Reset",details="Details",website="Official website",
              name="Distribution / edition",version="Version",support="Maintenance",
              count="result(s)",none="No results",error="Catalog unavailable",
              disclaimer="Informational catalog: an offered architecture does not guarantee compatibility.",
              close="Close",published="Published date",extended="Check LTS",past="Review needed",
              policy="Check policy",open_error="Could not open the browser."),
}


class CatalogPane(ttk.Frame):
    def __init__(self,parent,lang,open_iso=None):
        super().__init__(parent,padding=10)
        self.lang=lang
        self.iso_callback=open_iso
        self.data=None
        self.load_error=None
        try:
            self.data=load_catalog()
        except CatalogError as exc:
            self.load_error=str(exc)
        self.font=tkfont.nametofont("TkDefaultFont",root=self.winfo_toplevel())
        self.bold_font=self.font.copy()
        self.bold_font.configure(weight="bold")
        self.style=ttk.Style(self)
        self.style.configure("Catalog.Treeview",font=self.font,
                              rowheight=row_height(self.font.metrics("linespace"),self.bold_font.metrics("linespace")))
        self.style.configure("Catalog.Treeview.Heading",font=self.bold_font)

        self.columnconfigure(0,weight=1)
        self.rowconfigure(2,weight=1)
        search=ttk.Frame(self)
        search.grid(row=0,column=0,sticky="ew",pady=(0,7))
        search.columnconfigure(1,weight=1)
        self.search_label=ttk.Label(search)
        self.search_label.grid(row=0,column=0,sticky="w",padx=(0,8))
        self.search=tk.StringVar(master=self)
        ttk.Entry(search,textvariable=self.search).grid(row=0,column=1,sticky="ew",padx=(0,8))
        self.reset_button=ttk.Button(search,command=self.reset)
        self.reset_button.grid(row=0,column=2,sticky="e")

        filters=ttk.Frame(self)
        filters.grid(row=1,column=0,sticky="ew",pady=(0,8))
        self.labels={}
        self.filters={}
        for i,key in enumerate(("arch","desktop","channel")):
            filters.columnconfigure(i,weight=1,uniform="filters")
            label=ttk.Label(filters)
            label.grid(row=0,column=i,sticky="w",padx=(0,6))
            box=ttk.Combobox(filters,state="readonly",width=1)
            box.grid(row=1,column=i,sticky="ew",padx=(0,6))
            box.bind("<<ComboboxSelected>>",self.refresh)
            self.labels[key]=label
            self.filters[key]=box
        self.choices={
            "arch":[None,*ARCHITECTURES],
            "desktop":[None,*sorted({d for e in (self.data or {"entries":[]})["entries"] for d in e["desktops"]})],
            "channel":[None,*CHANNELS],
        }

        table=ttk.Frame(self)
        table.grid(row=2,column=0,sticky="nsew")
        table.columnconfigure(0,weight=1)
        table.rowconfigure(0,weight=1)
        self.tree=ttk.Treeview(table,columns=("name","version","desktop","arch","support"),
                               show="headings",style="Catalog.Treeview",selectmode="browse",height=5)
        self.tree.grid(row=0,column=0,sticky="nsew")
        sy=ttk.Scrollbar(table,orient="vertical",command=self.tree.yview)
        sx=ttk.Scrollbar(table,orient="horizontal",command=self.tree.xview)
        self.tree.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
        sy.grid(row=0,column=1,sticky="ns")
        sx.grid(row=1,column=0,sticky="ew")
        self.tree.bind("<<TreeviewSelect>>",self.selection_changed)
        self.tree.bind("<Double-1>",lambda event:self.open_details() if self.tree.identify_row(event.y) else None)
        self.tree.bind("<Return>",lambda _event:self.open_details())

        action=ttk.Frame(self)
        action.grid(row=3,column=0,sticky="ew",pady=(7,4))
        action.columnconfigure(0,weight=1)
        self.count=ttk.Label(action)
        self.count.grid(row=0,column=0,sticky="w")
        self.details=ttk.Button(action,command=self.open_details)
        self.details.grid(row=0,column=1,padx=(4,4))
        self.website=ttk.Button(action,command=self.open_website)
        self.website.grid(row=0,column=2,padx=(4,0))
        self.iso_button=ttk.Button(action,command=self.open_iso)
        self.iso_button.grid(row=1,column=1,columnspan=2,sticky="e",pady=(4,0))
        self.note=ttk.Label(self,justify="left",wraplength=500)
        self.note.grid(row=4,column=0,sticky="ew")
        self.bind("<Configure>",self.resize)
        self.search.trace_add("write",lambda *_:self.refresh())
        self.set_language(lang)

    def resize(self,event):
        self.note.configure(wraplength=max(200,event.width-24))

    def set_language(self,lang):
        self.lang=lang
        w=WORDS[lang]
        self.search_label.configure(text=w["search"])
        self.reset_button.configure(text=w["reset"])
        self.details.configure(text=w["details"])
        self.website.configure(text=w["website"])
        self.iso_button.configure(text="Télécharger ISO…" if lang=="fr" else "Get ISO…")
        for key,box in self.filters.items():
            previous=max(0,box.current())
            self.labels[key].configure(text=w[key])
            values=[w["all"]]
            for item in self.choices[key][1:]:
                values.append(CHANNELS[item][lang] if key=="channel" else display_desktop(item,lang) if key=="desktop" else item)
            box.configure(values=values)
            box.current(min(previous,len(values)-1))
        for key in ("name","version","desktop","arch","support"):
            self.tree.heading(key,text=w[key],anchor="w")
        self.refresh()

    def select_value(self,key):
        index=self.filters[key].current()
        return self.choices[key][index] if index>=0 else None

    def reset(self):
        for box in self.filters.values():
            box.current(0)
        self.search.set("")
        self.refresh()

    def refresh(self,_event=None):
        w=WORDS[self.lang]
        old=self.selected_id()
        self.tree.delete(*self.tree.get_children())
        if self.load_error:
            self.count.configure(text=w["error"])
            self.note.configure(text=self.load_error)
            self.selection_changed()
            return
        rows=filter_entries(self.data,self.search.get(),self.select_value("arch"),
                            self.select_value("desktop"),self.select_value("channel"))
        self.available={e["id"]:e for e in rows}
        sizes={key:self.bold_font.measure(w[key])+18 for key in ("name","version","desktop","arch","support")}
        for e in rows:
            badge={"published_standard":"published","extended_check":"extended","past_date":"past","check_policy":"policy"}[support_state(e)]
            values=(e["name"],e["version"],compact_list(display_desktop(d,self.lang) for d in e["desktops"]),
                    compact_list(e["architectures"]),w[badge])
            self.tree.insert("","end",iid=e["id"],values=values)
            for key,value in zip(sizes,values):
                sizes[key]=max(sizes[key],self.font.measure(value)+20)
        for key,width in sizes.items():
            self.tree.column(key,width=max(110,width),minwidth=max(80,width),stretch=False)
        if rows:
            selected=old if old in self.available else rows[0]["id"]
            self.tree.selection_set(selected)
            self.tree.focus(selected)
            self.tree.see(selected)
        self.count.configure(text=f'{len(rows)}/{len(self.data["entries"])} {w["count"]}' if rows else w["none"])
        self.note.configure(text=f'{freshness_text(self.data,self.lang)} · {w["disclaimer"]}')
        self.selection_changed()

    def selected_id(self):
        selected=self.tree.selection()
        return selected[0] if selected else None

    def selected(self):
        return getattr(self,"available",{}).get(self.selected_id())

    def selection_changed(self,_event=None):
        state="normal" if self.selected() else "disabled"
        self.details.configure(state=state)
        self.website.configure(state=state)
        self.iso_button.configure(state=state if self.iso_callback else "disabled")

    def open_iso(self,entry=None):
        e=entry or self.selected()
        if e and self.iso_callback:
            self.iso_callback(e, self.select_value("arch"))

    def open_website(self,entry=None):
        e=entry or self.selected()
        if e:
            try:
                if not open_browser(e["official_url"], fallback=webbrowser.open):
                    raise OSError("Browser unavailable")
            except (OSError,webbrowser.Error):
                messagebox.showerror("TuxAdvisor",WORDS[self.lang]["open_error"],parent=self.winfo_toplevel())

    def open_details(self):
        e=self.selected()
        if not e:
            return
        w=WORDS[self.lang]
        top=tk.Toplevel(self)
        top.title(e["name"])
        top.transient(self.winfo_toplevel())
        top.geometry(f'{min(820,max(450,top.winfo_screenwidth()-60))}x{min(620,max(350,top.winfo_screenheight()-90))}')
        frame=ttk.Frame(top,padding=12)
        frame.pack(fill="both",expand=True)
        ttk.Label(frame,text=e["name"],font=self.bold_font).pack(anchor="w",pady=(0,8))
        content=ttk.Frame(frame)
        content.pack(fill="both",expand=True)
        content.columnconfigure(0,weight=1)
        content.rowconfigure(0,weight=1)
        body=tk.Text(content,wrap="word",font=self.font,padx=10,pady=8,relief="flat",height=10)
        # Match the active theme's readable colors where provided.
        for option,style_option in (("background","fieldbackground"),("foreground","foreground")):
            color=self.style.lookup("TEntry",style_option)
            if color:
                try: body.configure(**{option:color})
                except tk.TclError: pass
        body.insert("1.0",entry_text(e,self.lang))
        body.configure(state="disabled")
        body.grid(row=0,column=0,sticky="nsew")
        scroll=ttk.Scrollbar(content,orient="vertical",command=body.yview)
        scroll.grid(row=0,column=1,sticky="ns")
        body.configure(yscrollcommand=scroll.set)
        buttons=ttk.Frame(frame)
        buttons.pack(fill="x",pady=(8,0))
        ttk.Button(buttons,text=w["website"],command=lambda:self.open_website(e)).pack(side="left")
        ttk.Button(buttons,text=w["close"],command=top.destroy).pack(side="right")
        top.bind("<Escape>",lambda _event:top.destroy())
