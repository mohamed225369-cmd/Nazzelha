"""Fetch official immutable upstream engine asset and verify pinned SHA-256."""
import hashlib, os, pathlib, urllib.request, subprocess
ROOT=pathlib.Path(__file__).parent
TAG="2026.11.23"
ASSETS={"nt":("yt-dlp.exe","622ed48023cac1daa52a3bf3a6ac38f03514de214b5f0fa069389fd0f6d17e5c"),"posix":("yt-dlp_linux","249ddb058234276bc449b9cd9492aad9f133bda5923c61a9e39983ae114ef17d")}
name,expected=ASSETS[os.name]
folder=ROOT/"tools";folder.mkdir(exist_ok=True)
dest=folder/("yt-dlp.exe" if os.name=="nt" else "yt-dlp")
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"NazzelhaDesktopBuild"}),timeout=120) as r:return r.read()
data=fetch(f"https://github.com/yt-dlp/yt-dlp/releases/download/{TAG}/{name}")
if hashlib.sha256(data).hexdigest()!=expected:raise SystemExit("Engine SHA256 mismatch")
dest.write_bytes(data);dest.chmod(0o755)
subprocess.run([str(dest),"--version"],check=True)
for n in ("LICENSE","THIRD_PARTY_LICENSES.txt"):
    (folder/("yt-dlp-"+n)).write_bytes(fetch(f"https://raw.githubusercontent.com/yt-dlp/yt-dlp/{TAG}/{n}"))
