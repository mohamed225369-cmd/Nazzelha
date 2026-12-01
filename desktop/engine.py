"""Local yt-dlp process adapter. No shell, credentials or remote backend."""
from __future__ import annotations
import os, re, sys, shutil, signal, subprocess, threading
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from dataclasses import dataclass

VERSION = "0.1.1"
ROOT = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
SITES = {
    "YouTube": {"youtube.com","www.youtube.com","m.youtube.com","youtu.be"},
    "Instagram": {"instagram.com","www.instagram.com","m.instagram.com"},
    "TikTok": {"tiktok.com","www.tiktok.com","m.tiktok.com","vm.tiktok.com","vt.tiktok.com"},
    "Facebook": {"facebook.com","www.facebook.com","m.facebook.com","web.facebook.com","fb.watch","www.fb.watch"},
}
ID = re.compile(r"^[a-zA-Z0-9_.-]{1,120}$")
def platform(url: str) -> str:
    if len(url)>4096 or any(c.isspace() or ord(c)<32 for c in url) or "\\" in url:
        raise ValueError("Enter a valid public video URL.")
    p = urlsplit(url)
    if p.scheme != "https" or p.username or p.password or p.port not in (None,443):
        raise ValueError("Only public HTTPS links are accepted.")
    for name, hosts in SITES.items():
        if p.hostname in hosts:
            if p.hostname=="youtu.be" and re.fullmatch(r"/[A-Za-z0-9_-]+/?",p.path): return name
            if name=="YouTube" and (p.path=="/watch" and parse_qs(p.query).get("v") or re.match(r"^/(shorts|live)/[A-Za-z0-9_-]+/?$",p.path)): return name
            if name=="Instagram" and re.match(r"^/(reel|reels|p|tv|share)/[^/]+",p.path): return name
            if name=="TikTok" and (p.hostname in {"vm.tiktok.com","vt.tiktok.com"} and p.path.strip("/") or re.search(r"/video/\d+",p.path) or p.path.startswith("/t/")): return name
            if name=="Facebook" and (p.hostname in {"fb.watch","www.fb.watch"} and p.path.strip("/") or re.search(r"/(videos|reel|reels|share)(/|$)",p.path) or p.path in {"/watch","/watch/","/video.php"}): return name
            raise ValueError("Use a direct link to a public video, Reel or Short.")
    raise ValueError("Supported sites: YouTube, Instagram, TikTok and Facebook.")

def tool(name: str) -> str | None:
    suffix = ".exe" if os.name=="nt" else ""
    # Never mix a system FFmpeg with bundled FFprobe or trust PATH.
    p = ROOT/"tools"/(name+suffix)
    return str(p.resolve()) if p.is_file() else None

def ffmpeg_ready() -> bool:
    return bool(tool("ffmpeg") and tool("ffprobe"))

def base_command() -> list[str]:
    exe = tool("yt-dlp")
    if not exe: raise RuntimeError("yt-dlp was not found. Extract the full official package.")
    args=[exe,"--ignore-config","--no-playlist","--no-mtime","--socket-timeout","20","--retries","3","--fragment-retries","3","--no-color"]
    ff=tool("ffmpeg")
    deno=tool("deno")
    if not ff or not tool("ffprobe") or not deno:
        raise RuntimeError("Portable tools are missing. Extract the full official archive again.")
    args += ["--ffmpeg-location",str(Path(ff).parent),"--no-js-runtimes","--js-runtimes","deno:"+deno]
    return args

def inspect_command(url: str) -> list[str]:
    platform(url)
    return base_command()+["--skip-download","--dump-single-json","--",url]

@dataclass(frozen=True)
class Choice:
    label: str
    selector: str
    mode: str
    convert: bool=False

def choices(info: dict, ffmpeg: bool) -> list[Choice]:
    if info.get("_type") in {"playlist","multi_video"} or info.get("entries") is not None:
        raise ValueError("This release supports single videos only.")
    result=[]
    good=[]
    for f in info.get("formats") or []:
        fid=str(f.get("format_id") or "")
        if not ID.fullmatch(fid) or f.get("has_drm") or not f.get("url"): continue
        v=f.get("vcodec"); a=f.get("acodec")
        video=bool(v and v!="none"); audio=bool(a and a!="none")
        if not video and not audio: continue
        ext=str(f.get("ext") or "?")
        size=f.get("filesize") or f.get("filesize_approx")
        size_label=f" · {'~' if not f.get('filesize') else ''}{size/1e6:.1f} MB" if isinstance(size,(int,float)) and size>0 else ""
        quality=f"{f['height']}p" if video and isinstance(f.get("height"),int) else (str(f.get("format_note") or "Original") if video else (f"{f['abr']:.0f} kbps" if isinstance(f.get("abr"),(int,float)) else "Source bitrate"))
        good.append((fid,video,audio,quality,ext,size_label))
    has_audio=any(a and not v for _,v,a,*_ in good)
    for fid,v,a,q,ext,size in reversed(good):
        label=f"{q} · {ext} · {fid}{size}"
        if v and a: result.append(Choice(label,fid,"Video + audio"))
        elif v:
            result.append(Choice(label,fid,"Video only"))
            if ffmpeg and has_audio: result.append(Choice(f"{q} · {ext} + source audio · {fid}",fid+"+bestaudio","Video + audio"))
        elif a:
            result.append(Choice(label,fid,"Audio only"))
            if ffmpeg: result.append(Choice(f"{q} · {ext} → MP3 · {fid}",fid,"Audio only",True))
    return result

def download_command(url: str, choice: Choice, folder: Path) -> list[str]:
    platform(url)
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,120}(?:\+bestaudio)?",choice.selector):
        raise ValueError("Invalid source format.")
    if (choice.convert or "+" in choice.selector) and not ffmpeg_ready():
        raise RuntimeError("FFmpeg and FFprobe are needed for conversion or merging.")
    folder=folder.resolve()
    if not folder.is_dir(): raise ValueError("Choose an existing output folder.")
    args=base_command()+["--newline","--progress","--progress-template","download:NZ_PROGRESS:%(progress._percent_str)s","--print","after_move:NZ_FILE:%(filepath)s","--no-simulate","--no-overwrites","--windows-filenames","-P",str(folder),"-o","%(title).150B [%(id)s].%(ext)s","-f",choice.selector]
    if choice.convert: args+=["-x","--audio-format","mp3","--audio-quality","0"]
    return args+["--",url]

class Runner:
    def __init__(self):
        self.lock=threading.Lock(); self.process=None; self.cancelled=threading.Event()
    def cancel(self):
        self.cancelled.set()
        with self.lock: p=self.process
        if p is not None and p.poll() is None:
            try:
                if os.name=="nt":
                    subprocess.run(["taskkill","/PID",str(p.pid),"/T","/F"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW,timeout=10)
                else: os.killpg(p.pid,signal.SIGKILL)
            except (OSError,subprocess.SubprocessError): 
                try: p.kill()
                except OSError: pass
    def run(self,args,emit=None,timeout=None):
        if self.cancelled.is_set(): raise RuntimeError("Cancelled.")
        kw={"creationflags":subprocess.CREATE_NO_WINDOW|subprocess.CREATE_NEW_PROCESS_GROUP} if os.name=="nt" else {"start_new_session":True}
        # Explicit UTF-8 avoids platform locale mismatches.
        env=dict(os.environ,PYTHONIOENCODING="utf-8",PYTHONUTF8="1",NO_COLOR="1")
        if getattr(sys,"frozen",False) and os.name!="nt":
            if "LD_LIBRARY_PATH_ORIG" in env: env["LD_LIBRARY_PATH"]=env["LD_LIBRARY_PATH_ORIG"]
            else: env.pop("LD_LIBRARY_PATH",None)
        with self.lock:
            if self.cancelled.is_set(): raise RuntimeError("Cancelled.")
            p=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT if emit else subprocess.PIPE,text=True,encoding="utf-8",errors="replace",env=env,**kw)
            self.process=p
        try:
            if emit:
                tail=[]
                for line in p.stdout:
                    line=line.rstrip(); tail.append(line); tail=tail[-12:]; emit(line)
                code=p.wait()
                if self.cancelled.is_set(): raise RuntimeError("Cancelled.")
                if code: raise RuntimeError("\n".join(tail) or "Download failed.")
                return ""
            try: out,err=p.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                self.cancel(); p.communicate(); raise RuntimeError("Link analysis timed out.")
            if self.cancelled.is_set(): raise RuntimeError("Cancelled.")
            if p.returncode: raise RuntimeError((err or out or "Engine failed.")[-1600:])
            return out
        finally:
            with self.lock: self.process=None
