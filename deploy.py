"""Build a private Linux kit or add one user service to an existing LLM Wiki project."""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
DEB = "LLM.Wiki_0.6.13_amd64.deb"
URL = "https://github.com/nashsu/llm_wiki/releases/download/v0.6.13/" + DEB
SHA = "eeeef272f40deddb9cb5dccd0fb7fb95f2298f11a6717bd429fcab4662b53725"
UNIT = "agent-wiki.service"
FILES = ["agent_wiki.py","aw_client.py","docx_source.py","demo.py","library.py","suite.py",
         "deploy.py","requirements.txt","requirements-server.txt","test_native.py","test_suite.py",
         "check_http.py","LICENSE","README.md","docs/suite.md","docs/agent-deploy.txt",
         "console/admin.js","console/index.html","console/style.css","server/https.conf",
         "client/http.example.toml","server/wiki-button.conf","SECURITY.md","AGENTS.md",".agents/skills/enterprise-wiki/SKILL.md"]


def run(*cmd):
    subprocess.run(cmd,check=True,cwd=ROOT)


def check_deb(file):
    if not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest()!=SHA:
        sys.exit("Unexpected upstream package. Stop.")


def linux():
    if sys.platform!="linux" or platform.machine()!="x86_64":
        sys.exit("This installer targets Linux x86_64.")


def bundle(dest):
    linux()
    dest = dest.resolve()
    if Path(str(dest)+".tar.gz").exists():
        sys.exit("Archive already exists.")
    dest.mkdir(mode=0o700,parents=True,exist_ok=False)
    for file in FILES:
        (dest/file).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/file,dest/file)
    with urlopen(URL,timeout=90) as r,(dest/DEB).open("xb") as f:
        shutil.copyfileobj(r,f)
    check_deb(dest/DEB)
    run(sys.executable,"-m","pip","download","--only-binary=:all:","-r","requirements-server.txt","-d",dest/"wheels")
    with (dest/"SHA256SUMS").open("x") as out:
        for p in sorted(dest.rglob("*")):
            if p.is_file() and p.name!="SHA256SUMS":
                out.write(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+str(p.relative_to(dest))+"\n")
    print(shutil.make_archive(str(dest),"gztar",dest.parent,dest.name))


def install_wiki():
    linux()
    if shutil.which("llm-wiki") or Path("/usr/bin/llm-wiki").exists():
        sys.exit("Existing LLM Wiki found. Reuse it.")
    check_deb(ROOT/DEB)
    run("sudo","apt","install",ROOT/DEB)
    print("Open LLM Wiki as the project owner, configure approved models and create a project.")


def quote(v):
    v = str(v)
    if any(c in v for c in '\n\r"\\$%\x00'):
        raise ValueError("Unsupported path or URL")
    return '"'+v+'"'


def unit(root,project,state,origin,watch,wiki):
    cmd = [root/".server/bin/python","-B",root/"suite.py","--project",project,"--state",state,
           "serve","--origin",origin]
    if watch:
        cmd += ["--watch"]
    if wiki:
        cmd += ["--wiki",wiki]
    quote(state)
    return f"""[Unit]
Description=Agent-Wiki review and MCP
After=network.target

[Service]
Type=simple
UMask=0077
NoNewPrivileges=yes
PrivateTmp=yes
EnvironmentFile=-{state}/model.env
ExecStart={" ".join(quote(x) for x in cmd)}
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
"""


def install(a):
    linux()
    if os.geteuid()==0:
        sys.exit("Run as the non-root project owner with a systemd user session.")
    from urllib.parse import urlsplit
    origin = a.origin.rstrip("/")
    for url in [origin]+([a.wiki] if a.wiki else []):
        u=urlsplit(url)
        if not u.hostname or u.scheme!="https" or u.username or u.password or u.query or u.fragment or (url==origin and u.path):
            sys.exit("Provide a dedicated HTTPS origin and optionally an HTTPS Wiki URL.")
    project = a.project.resolve(strict=True)
    raw = project/"raw/sources"
    if not raw.is_dir() or raw.resolve()!=raw or not os.access(raw,os.W_OK):
        sys.exit("Expected an existing writable project/raw/sources")
    state = Path.home()/".local/state/agent-wiki"
    target = Path.home()/".config/systemd/user"/UNIT
    if any(p.is_relative_to(project) or project.is_relative_to(p) for p in (ROOT,state)):
        sys.exit("Keep code, state and project separate.")
    if target.exists() or target.is_symlink() or state.exists() or (ROOT/".server").exists():
        sys.exit("Existing installation or partial setup. Inspect before upgrading. No overwrite.")
    body = unit(ROOT,project,state,origin,a.watch,a.wiki)
    import socket
    with socket.socket() as probe:
        probe.bind(("127.0.0.1",8765))
    run("systemctl","--user","list-jobs","--no-pager")
    run(sys.executable,"-m","venv",".server")
    py = ROOT/".server/bin/python"
    offline = ["--no-index","--find-links=wheels"] if (ROOT/"wheels").is_dir() else []
    run(py,"-m","pip","install","--disable-pip-version-check",*offline,"-r","requirements-server.txt")
    run(py,"-m","pip","check")
    run(py,"-m","unittest","test_native","test_suite")
    state.mkdir(parents=True,mode=0o700)
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:
        f.write(body)
    run("systemctl","--user","daemon-reload")
    run("systemctl","--user","enable","--now",UNIT)
    import time
    for attempt in range(15):
        time.sleep(1)
        try:
            with urlopen("http://127.0.0.1:8765/health",timeout=2) as res:
                if res.status == 200:
                    print("Local listener ready. Configure TLS. No credentials issued.")
                    return
        except OSError:
            pass
    sys.exit("Service not ready. Inspect systemctl --user status agent-wiki.")


if __name__=="__main__":
    os.umask(0o077)
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("bundle").add_argument("dest",type=Path)
    sub.add_parser("install-wiki")
    s=sub.add_parser("install")
    s.add_argument("--project",type=Path,required=True)
    s.add_argument("--origin",required=True)
    s.add_argument("--wiki",default="")
    s.add_argument("--watch",action="store_true")
    a=p.parse_args()
    if a.cmd=="bundle":
        bundle(a.dest)
    elif a.cmd=="install-wiki":
        install_wiki()
    else:
        install(a)
