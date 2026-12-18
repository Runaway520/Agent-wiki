"""Choose a verified upstream installer by the native host, never by the chat client's OS."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parent
ASSETS=json.loads((ROOT/"installers/manifest.json").read_text(encoding="utf-8"))
MIRROR="https://github.com/Runaway520/Agent-wiki/releases/download/wiki-v0.6.13/"
OFFICIAL="https://github.com/nashsu/llm_wiki/releases/download/v0.6.13/"


def detect(system,machine,linux_family=None):
    cpu={"amd64":"x64","x86_64":"x64","x64":"x64","aarch64":"arm64","arm64":"arm64"}.get(machine.lower())
    prefix={"Windows":"windows","Darwin":"macos"}.get(system)
    if system=="Linux":
        family=set((linux_family or "").lower().split())
        if family & {"debian","ubuntu","linuxmint","raspbian"}:
            prefix="linux-deb"
        elif family & {"fedora","rhel","centos","rocky","almalinux","ol"}:
            prefix="linux-rpm"
    key=f"{prefix}-{cpu}"
    if key not in ASSETS:
        raise SystemExit("No native pinned package for this OS/architecture. Reuse a verified installation. No fallback to another CPU.")
    return key


def current():
    system,machine=platform.system(),platform.machine()
    family=None
    if system=="Linux":
        info=platform.freedesktop_os_release()
        family=info.get("ID","")+" "+info.get("ID_LIKE","")
    elif system=="Windows":
        machine=os.getenv("PROCESSOR_ARCHITEW6432") or os.getenv("PROCESSOR_ARCHITECTURE") or machine
    elif system=="Darwin" and machine=="x86_64":
        if subprocess.run(["sysctl","-n","hw.optional.arm64"],capture_output=True,text=True).stdout.strip()=="1":
            machine="arm64"
    return detect(system,machine,family)


def asset(dest,key=None):
    name,sha=ASSETS[key or current()]
    file=dest/name
    if file.exists():
        if file.is_symlink() or not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest()!=sha:
            raise SystemExit("Local package SHA-256 mismatch. Refusing to replace or run it.")
        return file
    origins=[MIRROR,OFFICIAL]
    if os.environ.get("AW_MIRROR_ONLY")=="1":
        origins=[MIRROR]
    for base in origins:
        with tempfile.TemporaryDirectory(dir=dest) as d:
            tmp=Path(d)/name
            try:
                with urlopen(base+name,timeout=120) as response,tmp.open("xb") as f:
                    shutil.copyfileobj(response,f,1024*1024)
            except (HTTPError,URLError,TimeoutError,ConnectionError):
                continue
            if hashlib.sha256(tmp.read_bytes()).hexdigest()!=sha:
                raise SystemExit("Downloaded package SHA-256 mismatch. Stop.")
            os.link(tmp,file)
            return file
    raise SystemExit("Verified package unavailable. Check proxy or supply the exact package locally.")


def windows_existing():
    bases=[os.getenv(x) for x in ("ProgramW6432","ProgramFiles","ProgramFiles(x86)","LOCALAPPDATA")]
    for base in bases:
        if not base:
            continue
        for rel in ("LLM Wiki/llm-wiki.exe","Programs/LLM Wiki/llm-wiki.exe","llm-wiki/llm-wiki.exe"):
            p=Path(base)/rel
            if p.is_file():
                return p
    return shutil.which("llm-wiki.exe")


def windows_install(msi):
    cmd=[str(Path(os.environ["SystemRoot"])/"System32/msiexec.exe"),"/i",str(msi),"/qn","/norestart"]
    result=subprocess.run(cmd,check=False)
    if result.returncode==3010:
        raise SystemExit("Windows Installer reports a restart is required. Do not force a reboot.")
    result.check_returncode()


def windows_login(name,cmd):
    """User-scoped login startup via HKCU. Never put a credential in this command."""
    import winreg
    keypath=r"Software\Microsoft\Windows\CurrentVersion\Run"
    line=subprocess.list2cmdline([str(x) for x in cmd])
    if len(line)>260:
        raise SystemExit("Use a shorter private install path for Windows startup")
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,keypath) as key:
        try:
            winreg.QueryValueEx(key,name)
        except FileNotFoundError:
            winreg.SetValueEx(key,name,0,winreg.REG_SZ,line)
        else:
            raise SystemExit("Login startup already present. Do not overwrite.")
    subprocess.Popen(cmd,creationflags=subprocess.CREATE_NO_WINDOW,close_fds=True,
                     stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
