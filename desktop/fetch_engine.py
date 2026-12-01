"""Download pinned, verified official runtime assets; never install system tools."""
import hashlib, os, pathlib, shutil, subprocess, tempfile, urllib.request, zipfile, tarfile

ROOT=pathlib.Path(__file__).resolve().parent
TOOLS=ROOT/"tools"
YTDLP_TAG="2026.11.23"
FFMPEG_TAG="autobuild-2026-12-01-04-42"
FFMPEG_REV="f45a79f629"
DENO_TAG="v2.9.8"
YTDLP={
    "nt":("yt-dlp.exe","622ed48023cac1daa52a3bf3a6ac38f03514de214b5f0fa069389fd0f6d17e5c"),
    "posix":("yt-dlp_linux","249ddb058234276bc449b9cd9492aad9f133bda5923c61a9e39983ae114ef17d"),
}
FFMPEG={
    "nt":("ffmpeg-N-129419-gf45a79f629-win64-gpl.zip","3b3e8a7d8b013ac8817ce45d80132519000fb8af604bd7b6c588a9e095ef93c5"),
    "posix":("ffmpeg-N-129419-gf45a79f629-linux64-gpl.tar.xz","faef0e50a3139266f578d07be1fe7938778ff24c00441e0e6a8f69c82d4b550c"),
}
DENO={
    "nt":("deno-x86_64-pc-windows-msvc.zip","cba84b26e0df5ae7f74fc66b86a95b866872a86292ebd84fa1e959927edd93bf"),
    "posix":("deno-x86_64-unknown-linux-gnu.zip","e890975bc2549807bbcc0b584ffafda72cc7c93349dd99c80483dd784f6c4609"),
}
SUFFIX=".exe" if os.name=="nt" else ""
def fetch(url,dest,digest=None):
    req=urllib.request.Request(url,headers={"User-Agent":"NazzelhaDesktopBuild"})
    with urllib.request.urlopen(req,timeout=180) as response,dest.open("wb") as out:
        shutil.copyfileobj(response,out)
    if digest:
        with dest.open("rb") as src: actual=hashlib.file_digest(src,"sha256").hexdigest()
        if actual!=digest: raise RuntimeError(f"SHA256 mismatch: {url}")
    return dest

def asset(repo,tag,table,tmp):
    name,digest=table[os.name]
    url=f"https://github.com/{repo}/releases/download/{tag}/{name}"
    return fetch(url,tmp/name,digest)

def extract_selected(archive,targets,prefix):
    # Only extract exact executable basenames and license/source notices.
    # No archive-controlled destination paths, symlinks or executable extras.
    found=set()
    def copy(name,src):
        p=pathlib.PurePosixPath(name)
        if p.name in targets and p.name not in found:
            dest=TOOLS/p.name
            with dest.open("wb") as out: shutil.copyfileobj(src,out)
            dest.chmod(0o755);found.add(p.name)
        elif p.name.lower().startswith(("license","licence","copying","notice","readme","source","copyright","third_party")):
            dest=TOOLS/"licenses"/(prefix+"-"+"-".join(p.parts[-2:]))
            if dest.parent!=TOOLS/"licenses":raise RuntimeError("Unsafe notice path")
            with dest.open("wb") as out: shutil.copyfileobj(src,out)
    if archive.suffix==".zip":
        with zipfile.ZipFile(archive) as z:
            for m in z.infolist():
                if m.is_dir():continue
                if pathlib.PurePosixPath(m.filename).name in targets or pathlib.PurePosixPath(m.filename).name.lower().startswith(("license","licence","copying","notice","readme","source","copyright","third_party")):
                    with z.open(m) as src:copy(m.filename,src)
    else:
        with tarfile.open(archive,"r:xz") as t:
            for m in t:
                if not m.isfile():continue
                if pathlib.PurePosixPath(m.name).name in targets or pathlib.PurePosixPath(m.name).name.lower().startswith(("license","licence","copying","notice","readme","source","copyright","third_party")):
                    with t.extractfile(m) as src:copy(m.name,src)
    if found!=targets:raise RuntimeError(f"Missing required executables: {targets-found}")

def main():
    if TOOLS.exists():shutil.rmtree(TOOLS)
    (TOOLS/"licenses").mkdir(parents=True)
    with tempfile.TemporaryDirectory() as d:
        tmp=pathlib.Path(d)
        y=asset("yt-dlp/yt-dlp",YTDLP_TAG,YTDLP,tmp)
        target=TOOLS/("yt-dlp"+SUFFIX);shutil.copy2(y,target);target.chmod(0o755)
        ff=asset("yt-dlp/FFmpeg-Builds",FFMPEG_TAG,FFMPEG,tmp)
        extract_selected(ff,{"ffmpeg"+SUFFIX,"ffprobe"+SUFFIX},"ffmpeg")
        deno=asset("denoland/deno",DENO_TAG,DENO,tmp)
        extract_selected(deno,{"deno"+SUFFIX},"deno")
    for n in ("LICENSE","THIRD_PARTY_LICENSES.txt"):
        fetch(f"https://raw.githubusercontent.com/yt-dlp/yt-dlp/{YTDLP_TAG}/{n}",TOOLS/"licenses"/("yt-dlp-"+n))
    fetch(f"https://raw.githubusercontent.com/denoland/deno/{DENO_TAG}/LICENSE.md",TOOLS/"licenses"/"deno-LICENSE.md")
    fetch(f"https://raw.githubusercontent.com/FFmpeg/FFmpeg/{FFMPEG_REV}/COPYING.GPLv3",TOOLS/"licenses"/"ffmpeg-COPYING.GPLv3")
    fetch(f"https://raw.githubusercontent.com/FFmpeg/FFmpeg/{FFMPEG_REV}/LICENSE.md",TOOLS/"licenses"/"ffmpeg-LICENSE.md")
    # Preserve exact source/build provenance for independently distributed components.
    shutil.copy2(ROOT/"THIRD_PARTY.md",TOOLS/"THIRD_PARTY.md")
    for name,flag in (("yt-dlp","--version"),("ffmpeg","-version"),("ffprobe","-version"),("deno","--version")):
        subprocess.run([str(TOOLS/(name+SUFFIX)),flag],check=True,timeout=45)
if __name__=="__main__":main()
