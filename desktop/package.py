import os, pathlib, shutil, subprocess, sys, hashlib
from engine import VERSION
root=pathlib.Path(__file__).resolve().parent
os.chdir(root)
subprocess.run([sys.executable,"-m","PyInstaller","--noconfirm","--clean","--onedir","--windowed","--name","Nazzelha","--add-data",str(root/"logo.xml")+":.","app.py"],check=True)
bundle=root/"dist"/"Nazzelha"
shutil.copytree(root/"tools",bundle/"tools",dirs_exist_ok=True)
shutil.copy2(root/"README.md",bundle/"README.md")
shutil.copy2(root/"setup-dependencies.ps1" if os.name=="nt" else root/"setup-dependencies.sh",bundle)
exe=bundle/("Nazzelha.exe" if os.name=="nt" else "Nazzelha")
# Smoke test the *packaged* GUI; Linux job runs under Xvfb.
subprocess.run(([str(exe),"--smoke"] if os.name=="nt" else ["xvfb-run","-a",str(exe),"--smoke"]),check=True,timeout=90)
out=root/"out";out.mkdir(exist_ok=True)
stem="Nazzelha-Windows-x64" if os.name=="nt" else "Nazzelha-Linux-x64"
archive=pathlib.Path(shutil.make_archive(str(out/stem),"zip" if os.name=="nt" else "gztar",root_dir=bundle.parent,base_dir=bundle.name))
(out/(archive.name+".sha256")).write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+"  "+archive.name+"\n",encoding="ascii")
