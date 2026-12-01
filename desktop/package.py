import os, pathlib, shutil, subprocess, sys, hashlib, tempfile
import engine
import test_media
root=pathlib.Path(__file__).resolve().parent
os.chdir(root)
subprocess.run([sys.executable,"-m","PyInstaller","--noconfirm","--clean","--onedir","--windowed","--name","Nazzelha","--add-data",str(root/"logo.xml")+":.","app.py"],check=True)
bundle=root/"dist"/"Nazzelha"
shutil.copytree(root/"tools",bundle/"tools",dirs_exist_ok=True)
shutil.copy2(root/"README.md",bundle/"README.md")
shutil.copy2(root/"THIRD_PARTY.md",bundle/"THIRD_PARTY.md")
out=root/"out";out.mkdir(exist_ok=True)
stem="Nazzelha-Windows-x64" if os.name=="nt" else "Nazzelha-Linux-x64"
archive=pathlib.Path(shutil.make_archive(str(out/stem),"zip" if os.name=="nt" else "gztar",root_dir=bundle.parent,base_dir=bundle.name))
# Validate the actual downloadable archive after extraction to a path with spaces.
# Do not use machine-level FFmpeg/Deno/yt-dlp; engine.tool only accepts local tools.
with tempfile.TemporaryDirectory(prefix="Nazzelha Portable ") as tmp:
    extracted=pathlib.Path(tmp)
    shutil.unpack_archive(str(archive),str(extracted))
    unpacked=extracted/"Nazzelha"
    exe=unpacked/("Nazzelha.exe" if os.name=="nt" else "Nazzelha")
    subprocess.run(([str(exe),"--smoke"] if os.name=="nt" else ["xvfb-run","-a",str(exe),"--smoke"]),cwd=extracted,check=True,timeout=180)
    test_media.run(unpacked)
with archive.open("rb") as src:digest=hashlib.file_digest(src,"sha256").hexdigest()
(out/(archive.name+".sha256")).write_text(digest+"  "+archive.name+"\n",encoding="ascii")
