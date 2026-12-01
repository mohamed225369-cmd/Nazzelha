"""Nazzelha desktop: responsive native Tk UI."""
from __future__ import annotations
import json, os, re, sys, threading, queue, webbrowser, subprocess
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import engine as e
from xml.etree import ElementTree as ET

DARK={"bg":"#14191F","panel":"#242B31","text":"#F7F5F2","muted":"#A7B1BC","accent":"#FF8075","ink":"#16191F"}
LIGHT={"bg":"#F7F5F2","panel":"#FFFFFF","text":"#14191F","muted":"#56616C","accent":"#FF8075","ink":"#14191F"}
MODES=("Video + audio","Video only","Audio only")
ASSET=Path(getattr(sys,"_MEIPASS",Path(__file__).parent))/"logo.xml"
SETTINGS=Path(os.environ.get("APPDATA",str(Path.home()/".config")))/"NazzelhaDesktop"/"settings.json"
RELEASE="https://github.com/mohamed225369-cmd/Nazzelha/releases"
def load_settings():
    try:
        v=json.loads(SETTINGS.read_text(encoding="utf-8"))
        return v if isinstance(v,dict) else {}
    except (OSError,ValueError): return {}
def save_settings(v):
    try:
        SETTINGS.parent.mkdir(parents=True,exist_ok=True)
        tmp=SETTINGS.with_suffix(".tmp");tmp.write_text(json.dumps(v),encoding="utf-8");tmp.replace(SETTINGS)
    except OSError: pass

def logo(canvas):
    # Render the exact curves from the Android vector; coral flat fill on Tk.
    ns="{http://schemas.android.com/apk/res/android}"
    try: root=ET.parse(ASSET).getroot()
    except OSError: return
    for path in root.iter("path"):
        tokens=re.findall(r"[MCLZ]|-?\d+(?:\.\d+)?",path.attrib[ns+"pathData"])
        i=0; points=[]; x=y=0
        def add(a,b): points.extend(((a-184)/880*52+3,(b-176)/880*52+3))
        while i<len(tokens):
            cmd=tokens[i];i+=1
            if cmd in ("M","L"):
                x,y=map(float,tokens[i:i+2]);i+=2;add(x,y)
            elif cmd=="C":
                a,b,c,d,f,g=map(float,tokens[i:i+6]);i+=6
                for k in range(1,21):
                    t=k/20;u=1-t
                    add(u**3*x+3*u*u*t*a+3*u*t*t*c+t**3*f,u**3*y+3*u*u*t*b+3*u*t*t*d+t**3*g)
                x,y=f,g
            elif cmd=="Z": pass
        if points: canvas.create_polygon(*points,fill="#FF7465",outline="")

class App:
    def __init__(self,root):
        self.root=root; self.settings=load_settings();self.events=queue.Queue();self.runner=None;self.info=None;self.url_for_info=None;self.all_choices=[];self.visible=[];self.closing=False
        self.theme=tk.StringVar(value="Light" if self.settings.get("theme")=="Light" else "Dark")
        self.url=tk.StringVar();self.mode=tk.StringVar(value=MODES[0]);self.folder=tk.StringVar(value=self.settings.get("folder") or str(Path.home()/"Downloads"))
        self.selection=tk.StringVar();self.status=tk.StringVar(value="Paste a public video link to begin.");self.platform=tk.StringVar(value="YouTube · Instagram · TikTok · Facebook");self.title=tk.StringVar(value="No video selected");self.progress=tk.DoubleVar();self.dep=tk.StringVar()
        root.title("Nazzelha Desktop • "+e.VERSION);root.geometry("900x720");root.minsize(650,650)
        self.style=ttk.Style(root);self.style.theme_use("clam")
        self.main=ttk.Frame(root,padding=24);self.main.pack(fill="both",expand=True)
        header=ttk.Frame(self.main);header.pack(fill="x")
        self.canvas=tk.Canvas(header,width=58,height=58,highlightthickness=0);self.canvas.pack(side="left")
        logo(self.canvas)
        ttk.Label(header,text="Nazzelha",style="Title.TLabel").pack(side="left",padx=12)
        ttk.Button(header,text="Switch theme",command=self.toggle).pack(side="right")
        ttk.Label(self.main,text="Download media you own or have permission to save.",style="Muted.TLabel",wraplength=570).pack(anchor="w",pady=(7,20))
        link=ttk.Frame(self.main,style="Panel.TFrame",padding=18);link.pack(fill="x")
        ttk.Label(link,text="VIDEO LINK",style="Panel.TLabel").pack(anchor="w")
        row=ttk.Frame(link,style="Panel.TFrame");row.pack(fill="x",pady=8)
        self.entry=ttk.Entry(row,textvariable=self.url);self.entry.pack(side="left",fill="x",expand=True,ipady=8)
        ttk.Button(row,text="Paste",command=self.paste).pack(side="left",padx=8)
        self.analyze=ttk.Button(row,text="Analyze link",style="Accent.TButton",command=self.analyze_link);self.analyze.pack(side="right")
        ttk.Label(link,textvariable=self.platform,style="Panel.TLabel",wraplength=570).pack(anchor="w")
        media=ttk.Frame(self.main,style="Panel.TFrame",padding=18);media.pack(fill="x",pady=14)
        ttk.Label(media,textvariable=self.title,style="Media.TLabel",wraplength=560).pack(anchor="w",pady=(0,12))
        modes=ttk.Frame(media,style="Panel.TFrame");modes.pack(fill="x")
        for m in MODES: ttk.Radiobutton(modes,text=m,value=m,variable=self.mode,command=self.populate).pack(side="left",padx=(0,12))
        self.combo=ttk.Combobox(media,state="readonly",textvariable=self.selection);self.combo.pack(fill="x",pady=(12,8),ipady=7)
        ttk.Label(media,text="Only formats returned by the source are listed. Sizes are shown when known.",style="Panel.TLabel",wraplength=570).pack(anchor="w")
        dest=ttk.Frame(self.main);dest.pack(fill="x")
        ttk.Label(dest,text="Save to").pack(side="left",padx=(0,8))
        ttk.Entry(dest,textvariable=self.folder).pack(side="left",fill="x",expand=True)
        ttk.Button(dest,text="Browse",command=self.browse).pack(side="left",padx=6)
        ttk.Button(dest,text="Open folder",command=self.open_folder).pack(side="right")
        self.bar=ttk.Progressbar(self.main,maximum=100,variable=self.progress);self.bar.pack(fill="x",pady=(20,6))
        ttk.Label(self.main,textvariable=self.status,wraplength=570).pack(anchor="w")
        controls=ttk.Frame(self.main);controls.pack(fill="x",pady=12)
        self.download=ttk.Button(controls,text="Download selected format",style="Accent.TButton",command=self.start_download,state="disabled");self.download.pack(side="left",ipady=5)
        self.cancel=ttk.Button(controls,text="Cancel",state="disabled",command=self.stop);self.cancel.pack(side="left",padx=10)
        ttk.Button(controls,text="Check releases",command=lambda:webbrowser.open(RELEASE)).pack(side="right")
        ttk.Label(self.main,textvariable=self.dep,style="Muted.TLabel",wraplength=570).pack(anchor="w")
        self.url.trace_add("write",self.changed);self.combo.bind("<<ComboboxSelected>>",lambda _:self.sync());self.entry.bind("<Return>",lambda _:self.analyze_link())
        root.protocol("WM_DELETE_WINDOW",self.close);self.paint();self.dependencies();self.poll()
    def paint(self):
        c=LIGHT if self.theme.get()=="Light" else DARK
        self.root.configure(bg=c["bg"]);self.canvas.configure(bg=c["bg"])
        for name,opts in {"TFrame":{"background":c["bg"]},"Panel.TFrame":{"background":c["panel"]},"TLabel":{"background":c["bg"],"foreground":c["text"]},"Muted.TLabel":{"background":c["bg"],"foreground":c["muted"]},"Title.TLabel":{"background":c["bg"],"foreground":c["text"],"font":("TkDefaultFont",24,"bold")},"Panel.TLabel":{"background":c["panel"],"foreground":c["text"]},"Media.TLabel":{"background":c["panel"],"foreground":c["text"],"font":("TkDefaultFont",15,"bold")},"TButton":{"background":c["panel"],"foreground":c["text"],"padding":8},"Accent.TButton":{"background":c["accent"],"foreground":c["ink"],"font":("TkDefaultFont",11,"bold"),"padding":10},"TEntry":{"fieldbackground":c["panel"],"foreground":c["text"],"insertcolor":c["text"]},"TCombobox":{"fieldbackground":c["panel"],"foreground":c["text"],"background":c["panel"],"arrowcolor":c["text"]},"TRadiobutton":{"background":c["panel"],"foreground":c["text"]},"Horizontal.TProgressbar":{"background":c["accent"],"troughcolor":c["panel"]}}.items(): self.style.configure(name,**opts)
        self.style.map("TCombobox",fieldbackground=[("readonly",c["panel"])],foreground=[("readonly",c["text"])])
        for n in ("TButton","Accent.TButton"): self.style.map(n,background=[("active",c["accent"])],foreground=[("active",c["ink"]),("disabled",c["muted"])])
    def toggle(self): self.theme.set("Light" if self.theme.get()=="Dark" else "Dark");self.paint();self.persist()
    def persist(self): save_settings({"theme":self.theme.get(),"folder":self.folder.get()})
    def dependencies(self): self.dep.set("All-in-one portable engine ready • yt-dlp / FFmpeg / FFprobe / Deno" if all(e.tool(n) for n in ("yt-dlp","ffmpeg","ffprobe","deno")) else "Incomplete package. Extract the entire official archive again.")
    def paste(self):
        try:self.url.set(self.root.clipboard_get().strip())
        except tk.TclError:pass
    def changed(self,*_):
        try:self.platform.set("Detected: "+e.platform(self.url.get().strip()))
        except ValueError:self.platform.set("YouTube · Instagram · TikTok · Facebook")
        if self.url.get().strip()!=self.url_for_info:
            self.info=None;self.all_choices=[];self.visible=[];self.combo["values"]=();self.selection.set("");self.title.set("No video selected")
        self.sync()
    def sync(self):
        idle=self.runner is None
        self.analyze.configure(state="normal" if idle else "disabled")
        self.download.configure(state="normal" if idle and self.combo.current()>=0 and self.url_for_info==self.url.get().strip() else "disabled")
        self.cancel.configure(state="disabled" if idle else "normal")
        self.entry.configure(state="normal" if idle else "disabled")
    def browse(self):
        p=filedialog.askdirectory(initialdir=self.folder.get() if Path(self.folder.get()).is_dir() else str(Path.home()))
        if p:self.folder.set(p);self.persist()
    def open_folder(self):
        p=Path(self.folder.get())
        if not p.is_dir():messagebox.showerror("Folder","Choose an existing directory.");return
        if os.name=="nt":os.startfile(str(p))
        else:subprocess.Popen(["xdg-open",str(p.resolve())])
    def populate(self):
        self.visible=[c for c in self.all_choices if c.mode==self.mode.get()]
        self.combo["values"]=[c.label for c in self.visible];self.selection.set("")
        if self.visible:self.combo.current(0)
        self.sync()
    def work(self,fn):
        r=e.Runner();self.runner=r;self.sync()
        def job():
            try: self.events.put(("done",fn(r)))
            except Exception as ex:self.events.put(("error",str(ex)))
        threading.Thread(target=job,daemon=True).start()
    def analyze_link(self):
        if self.runner:return
        self.dependencies();u=self.url.get().strip()
        try:cmd=e.inspect_command(u)
        except (ValueError,RuntimeError) as ex:messagebox.showerror("Link",str(ex));return
        self.info=None;self.url_for_info=None;self.all_choices=[];self.populate();self.progress.set(0);self.status.set("Analyzing source formats…")
        def task(r):
            data=json.loads(r.run(cmd,timeout=120));return ("info",u,data,e.choices(data,e.ffmpeg_ready()))
        self.work(task)
    def start_download(self):
        if self.runner or self.url_for_info!=self.url.get().strip():return
        i=self.combo.current()
        if not 0<=i<len(self.visible):return
        try:
            folder=Path(self.folder.get()).expanduser();folder.mkdir(parents=True,exist_ok=True);cmd=e.download_command(self.url_for_info,self.visible[i],folder)
        except (ValueError,OSError,RuntimeError) as ex:messagebox.showerror("Download",str(ex));return
        self.persist();self.progress.set(0);self.status.set("Downloading selected source…")
        def task(r):
            r.run(cmd,emit=lambda line:self.events.put(("line",line)));return ("saved",)
        self.work(task)
    def stop(self):
        if self.runner:
            self.status.set("Cancelling…");threading.Thread(target=self.runner.cancel,daemon=True).start()
    def poll(self):
        try:
            for _ in range(100):
                kind,v=self.events.get_nowait()
                if kind=="line":
                    m=re.search(r"NZ_PROGRESS:\s*(\d+(?:\.\d+)?)%",v)
                    if m:self.progress.set(min(99,float(m.group(1))));self.status.set("Current stream: "+m.group(1)+"% · finishing may require merging")
                    elif v.startswith("NZ_FILE:"):self.status.set("Saving "+Path(v[8:]).name)
                else:
                    self.runner=None;self.sync()
                    if kind=="error":self.status.set("Cancelled." if v=="Cancelled." else "Operation failed.");messagebox.showerror("Nazzelha",v[-1600:]) if not self.closing and v!="Cancelled." else None
                    elif v[0]=="info":
                        _,u,self.info,self.all_choices=v
                        if u==self.url.get().strip():
                            self.url_for_info=u;self.title.set(str(self.info.get("title") or "Video")[:160]);self.populate()
                            if not self.visible:
                                for mode in MODES:
                                    if any(c.mode==mode for c in self.all_choices):self.mode.set(mode);self.populate();break
                            self.status.set(f"{len(self.all_choices)} available options." if self.all_choices else "No downloadable source formats found.")
                    else:self.progress.set(100);self.status.set("Download completed.")
                    if self.closing:self.root.destroy();return
        except queue.Empty:pass
        self.root.after(80,self.poll)
    def close(self):
        self.persist()
        if self.runner:
            if messagebox.askyesno("Quit","Cancel the current operation and exit?"):self.closing=True;self.stop()
        else:self.root.destroy()

if __name__=="__main__":
    if "--version" in sys.argv:print(e.VERSION);sys.exit(0)
    root=tk.Tk();app=App(root)
    if "--smoke" in sys.argv:
        root.update_idletasks();assert app.main.winfo_exists();assert app.download.instate(["disabled"])
        for name,flag in (("yt-dlp","--version"),("ffmpeg","-version"),("ffprobe","-version"),("deno","--version")):
            exe=e.tool(name)
            assert exe and Path(exe).parent==e.ROOT/"tools",name
            assert e.Runner().run([exe,flag],timeout=30).strip(),name
        cmd=e.base_command();assert cmd[cmd.index("--ffmpeg-location")+1]==str(e.ROOT/"tools")
        assert cmd[cmd.index("--js-runtimes")+1]=="deno:"+e.tool("deno")
        app.toggle();app.toggle();root.after(300,root.destroy)
    root.mainloop()
