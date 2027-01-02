import tkinter as tk
from tkinter import ttk, font
from .catalog import load_catalog, CatalogError, freshness_text
from .recommend import recommend, USES, LEVELS
from .gui_layout import row_height

WORDS={
'fr': ['Usage','Niveau','Bureau','Stockage libre (Go, facultatif)','Privilégier la stabilité','Analyser','Distribution','Score indicatif','État','Effectuer un scan matériel avant de lancer les recommandations.','À vérifier','Écarté','Saisir un nombre positif ou laisser vide.','Le score ne garantit pas la compatibilité. Tester en session live.'],
'en': ['Use','Experience','Desktop','Free storage (GB, optional)','Prefer stability','Analyze','Distribution','Indicative score','Status','Scan hardware before requesting recommendations.','Unverified','Excluded','Enter a positive number or leave blank.','Score does not guarantee compatibility. Test in a live session.']}
LABELS={'fr':(('Bureautique','Gaming','Développement','Serveur','Multimédia'),('Débutant','Intermédiaire','Avancé'),'Sans préférence'), 'en':(('General','Gaming','Development','Server','Media'),('Beginner','Intermediate','Advanced'),'Any')}
MESSAGES={
'device_check':('Vérifier les pilotes, le démarrage et le modèle exact.','Check drivers, boot and exact device.'),'architecture_mismatch':('Architecture non proposée.','Architecture not offered.'),'architecture_unknown':('Architecture inconnue.','Unknown architecture.'),'platform_check':('Image et prise en charge spécifiques à la machine à vérifier.','Check device-specific image and support.'),'installer_only':('Architecture de l’installateur, pas garantie du bureau.','Installer architecture, not desktop guarantee.'),'requirements_missing':('Exigences chiffrées absentes du catalogue.','No quantified requirements in catalog.'),'desktop_match':('Bureau souhaité proposé.','Preferred desktop offered.'),'stable':('Cycle stable ou LTS.','Stable or LTS cycle.'),'support_past':('Échéance publiée dépassée.','Published support date passed.'),'support_check':('Politique de support à vérifier.','Check support policy.'),'light':('Bureau léger adapté à une RAM limitée.','Light desktop for limited RAM.'),'heavy':('Bureau potentiellement gourmand.','Potentially heavy desktop.'),'gaming':('Distribution orientée jeu.','Gaming-focused distribution.'),'nvidia':('Vérifier pilote NVIDIA et Secure Boot.','Check NVIDIA driver and Secure Boot.'),'development':('Famille généraliste pour le développement.','General-purpose family for development.'),'server_catalog':('Catalogue desktop : serveur non évalué spécifiquement.','Desktop catalog: server not specifically assessed.'),'beginner':('Famille privilégiée pour débuter (heuristique).','Beginner-oriented family (heuristic).'),'advanced':('Installation et maintenance avancées.','Advanced installation and maintenance.'),'advanced_choice':('Personnalisation avancée.','Advanced customization.'),'storage_check':('Espace libre non mesuré : capacité totale insuffisante pour conclure.','Free space not measured: total capacity cannot establish suitability.')}

def explain(code,lang):
    if code in MESSAGES: return MESSAGES[code][lang=='en']
    parts=code.split(':'); metric={'ram':('RAM','RAM'),'cpu_cores':('Cœurs CPU','CPU cores'),'cpu_clock':('Fréquence CPU','CPU clock'),'free_storage':('Stockage libre','Free storage')}[parts[1]][lang=='en']
    prefix={'fr':{'unknown':'Non mesuré','below':'Sous le seuil','meets':'Seuil atteint'},'en':{'unknown':'Not measured','below':'Below threshold','meets':'Threshold met'}}[lang][parts[0]]
    return prefix+' : '+metric+(' ('+parts[2]+')' if len(parts)>2 else '')

class RecommendPane(ttk.Frame):
    def __init__(self,parent,lang,get_hardware,open_iso=None):
        super().__init__(parent,padding=8); self.lang=lang; self.get_hardware=get_hardware; self.results=[]; self.iso_callback=open_iso
        controls=ttk.Frame(self); controls.pack(fill='x'); self.labels=[]; self.boxes=[]
        for i in range(3):
            label=ttk.Label(controls); label.grid(row=0,column=i,sticky='w'); self.labels.append(label)
            box=ttk.Combobox(controls,state='readonly',width=15); box.grid(row=1,column=i,sticky='ew',padx=(0,5)); self.boxes.append(box); controls.columnconfigure(i,weight=1)
        self.storage_label=ttk.Label(controls); self.storage_label.grid(row=2,column=0,columnspan=2,sticky='w')
        self.storage=ttk.Entry(controls,width=12); self.storage.grid(row=3,column=0,sticky='w')
        self.stability=tk.BooleanVar(value=True); self.check=ttk.Checkbutton(controls,variable=self.stability); self.check.grid(row=3,column=1,sticky='w')
        self.button=ttk.Button(controls,command=self.refresh); self.button.grid(row=3,column=2,sticky='e')
        self.notice=ttk.Label(self,wraplength=550); self.notice.pack(fill='x',pady=4); self.bind('<Configure>',lambda e:self.notice.configure(wraplength=max(200,e.width-20)))
        frame=ttk.Frame(self); frame.pack(fill='both',expand=True); frame.rowconfigure(0,weight=1); frame.columnconfigure(0,weight=1)
        ttk.Style(self).configure('Recommend.Treeview',rowheight=row_height(font.nametofont('TkDefaultFont').metrics('linespace'),font.nametofont('TkHeadingFont').metrics('linespace')))
        self.tree=ttk.Treeview(frame,columns=('name','score','status'),show='headings',height=5,style='Recommend.Treeview'); self.tree.grid(row=0,column=0,sticky='nsew')
        scroll=ttk.Scrollbar(frame,command=self.tree.yview); scroll.grid(row=0,column=1,sticky='ns'); self.tree.configure(yscrollcommand=scroll.set)
        for c,w in [('name',240),('score',110),('status',130)]: self.tree.column(c,width=w,minwidth=70)
        self.iso_button=ttk.Button(self,command=self.open_iso); self.iso_button.pack(anchor="e",pady=4)
        detail=ttk.Frame(self); detail.pack(fill='both',expand=True,pady=(5,0)); self.detail=tk.Text(detail,height=5,wrap='word',font='TkDefaultFont',state='disabled'); self.detail.pack(side='left',fill='both',expand=True); s=ttk.Scrollbar(detail,command=self.detail.yview); s.pack(side='right',fill='y'); self.detail.configure(yscrollcommand=s.set)
        self.tree.bind('<<TreeviewSelect>>',self.show_detail); self.set_language(lang)
    def set_language(self,lang):
        self.lang=lang; w=WORDS[lang]; labels=LABELS[lang]
        for i,(label,box,values) in enumerate(zip(self.labels,self.boxes,(labels[0],labels[1],(labels[2],'GNOME','KDE Plasma','Cinnamon','Xfce','LXQt','MATE')))):
            idx=max(0,box.current()); label.configure(text=w[i]); box.configure(values=values); box.current(idx)
        self.storage_label.configure(text=w[3]); self.check.configure(text=w[4]); self.button.configure(text=w[5]);
        for c,t in zip(('name','score','status'),w[6:9]): self.tree.heading(c,text=t)
        self.iso_button.configure(text="Télécharger ISO…" if lang=="fr" else "Get ISO…")
        self.invalidate()
    def invalidate(self):
        self.iso_button.configure(state="disabled"); self.results=[]; self.tree.delete(*self.tree.get_children()); self.write(''); self.notice.configure(text=WORDS[self.lang][9] if not self.get_hardware() else WORDS[self.lang][13])
    def write(self,text):
        self.detail.configure(state='normal'); self.detail.delete('1.0','end'); self.detail.insert('1.0',text); self.detail.configure(state='disabled')
    def refresh(self):
        self.invalidate(); w=WORDS[self.lang]; hw=self.get_hardware()
        if not hw:return
        try:
            import math
            raw=self.storage.get().strip().replace(',','.'); free=float(raw) if raw else None
            if free is not None and (not math.isfinite(free) or free<0): raise ValueError()
        except ValueError: self.notice.configure(text=w[12]); return
        try: data=load_catalog()
        except CatalogError as e: self.notice.configure(text=str(e)); return
        self.results=recommend(data,hw,USES[self.boxes[0].current()],LEVELS[self.boxes[1].current()],self.boxes[2].get() if self.boxes[2].current()>0 else None,self.stability.get(),free)
        self.notice.configure(text=w[13]+' '+freshness_text(data,self.lang))
        for i,r in enumerate(self.results): self.tree.insert('', 'end',iid=str(i),values=(r['entry']['name'],r['score'] if r['score'] is not None else '—',w[10] if r['score'] is not None else w[11]))
        if self.results: self.tree.selection_set('0'); self.show_detail()
    def show_detail(self,event=None):
        sel=self.tree.selection()
        self.iso_button.configure(state="disabled")
        if not sel or not self.results:return
        r=self.results[int(sel[0])]; self.iso_button.configure(state="normal" if self.iso_callback and r["score"] is not None else "disabled"); self.write('\n'.join([r['entry']['name']+' — '+r['entry']['version']]+['+ '+explain(x,self.lang) for x in r['reasons']]+['• '+explain(x,self.lang) for x in r['warnings']]+[r['entry']['official_url']]))

    def open_iso(self):
        sel=self.tree.selection()
        if sel and self.results and self.iso_callback:
            result=self.results[int(sel[0])]
            if result["score"] is not None:
                self.iso_callback(result["entry"])
