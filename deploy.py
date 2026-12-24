"""Provision the native Wiki and the reviewed Markdown media service."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile
import desktop
import subprocess
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
from platform_install import ASSETS, asset, current, windows_install, windows_login

UNIT = "agent-wiki.service"
FILES = ["platform_install.py","installers/manifest.json","installers/LICENSE-LLM-Wiki.txt","win_launch.py","agent_wiki.py","aw_client.py","docx_source.py","demo.py","library.py","suite.py",
         "deploy.py","desktop.py","install.py","try_wiki.py","reader.py","wiki_pages.py","test_pages.py","test_platform.py","requirements.txt","requirements-server.txt","test_native.py","test_suite.py",
         "check_http.py","LICENSE","LICENSE-MIT-HISTORICAL.txt","README.md","docs/suite.md","docs/agent-deploy.txt",
         "console/admin.js","console/index.html","console/style.css","server/https.conf",
         "client/http.example.toml","docs/builder.md","docs/reader.md","docs/operations.md","docs/index.html","SECURITY.md","AGENTS.md",".agents/skills/agent-wiki/SKILL.md",
         ".agents/skills/agent-wiki/LICENSE",
         ".agents/skills/agent-wiki/agents/openai.yaml",
         ".agents/skills/agent-wiki/references/mcp.md",
         ".agents/skills/agent-wiki/references/admin.md",
         ".agents/skills/agent-wiki/references/generation.md",
         ".agents/skills/agent-wiki/scripts/check_setup.py",
         ".agents/skills/agent-wiki/assets/connection.example.yaml",
         ".agents/skills/agent-wiki/references/connection.md",
         ".agents/skills/agent-wiki/scripts/check_connection.py",
         ".agents/skills/agent-wiki/scripts/requirements-client.txt",
         ".agents/skills/agent-wiki/scripts/wiki_profile.py",
         ".agents/skills/agent-wiki/scripts/wiki_transport.py",
         ".agents/skills/agent-wiki/修改说明.md",
         ".agents/skills/agent-wiki/references/suite.md",
         ".agents/skills/agent-wiki/references/operations.md",
         ".agents/skills/agent-wiki/references/builder.md",
         ".agents/skills/agent-wiki/references/knowledge.md",
         ".agents/skills/agent-wiki/references/reader.md",
         ".agents/skills/agent-wiki/assets/http.example.toml",
         ".agents/skills/agent-wiki/assets/agent-deploy.txt"]


def run(*cmd):
    subprocess.run(cmd,check=True,cwd=ROOT)


def supported():
    if sys.platform not in ("linux","darwin","win32"):
        sys.exit("Use Windows, macOS or Linux.")


def bundle(dest):
    supported()
    dest = dest.resolve()
    if Path(str(dest)+".tar.gz").exists():
        sys.exit("Archive already exists.")
    dest.mkdir(mode=0o700,parents=True,exist_ok=False)
    for file in FILES:
        (dest/file).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/file,dest/file)
    asset(dest)
    run(sys.executable,"-m","pip","download","--only-binary=:all:","-r","requirements-server.txt","-d",dest/"wheels")
    with (dest/"SHA256SUMS").open("x",encoding="utf-8",newline="\n") as out:
        for p in sorted(dest.rglob("*")):
            if p.is_file() and p.name!="SHA256SUMS":
                out.write(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.relative_to(dest).as_posix()+"\n")
    print(shutil.make_archive(str(dest),"gztar",dest.parent,dest.name))


def install_wiki():
    supported()
    if desktop.existing():
        print("Reusing existing Wiki")
        return
    with tempfile.TemporaryDirectory() as tmp:
        name=ASSETS[current()][0]
        file=asset(ROOT if (ROOT/name).is_file() else Path(tmp))
        if sys.platform=="darwin":
            desktop.mac_install(file)
        elif sys.platform=="win32":
            windows_install(file)
        elif file.suffix==".rpm":
            run("sudo","-n","dnf","install","-y",file)
        else:
            run("sudo","-n","apt-get","install","-y",file)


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
    supported()
    if hasattr(os,"geteuid") and os.geteuid()==0:
        sys.exit("Run as the non-root project owner with a systemd user session.")
    from urllib.parse import urlsplit
    origin = a.origin.rstrip("/")
    if origin!="http://127.0.0.1:8765" and not origin.startswith("https://"):
        sys.exit("Use a dedicated HTTPS origin or the local-only address")
    for url in ([] if origin=="http://127.0.0.1:8765" else [origin])+([a.wiki] if a.wiki else []):
        u=urlsplit(url)
        if not u.hostname or u.scheme!="https" or u.username or u.password or u.query or u.fragment or (url==origin and u.path):
            sys.exit("Provide a dedicated HTTPS origin and optionally an HTTPS Wiki URL.")
    project = a.project.resolve(strict=True)
    raw = project/"raw/sources"
    if not raw.is_dir() or raw.resolve()!=raw or not (project/"schema.md").is_file() or not (project/"wiki").is_dir():
        sys.exit("Expected a native Wiki project with schema.md, raw/sources and wiki")
    state = Path.home()/".local/state/agent-wiki"
    mac=sys.platform=="darwin"
    win=sys.platform=="win32"
    target = Path.home()/("Library/LaunchAgents/org.agentwiki.mcp.plist" if mac else ".config/systemd/user/"+UNIT)
    if win:
        target=state/"windows.json"
    if any(p.is_relative_to(project) or project.is_relative_to(p) for p in (ROOT,state)):
        sys.exit("Keep code, state and project separate.")
    if target.exists() or target.is_symlink() or state.exists() or (ROOT/".server").exists():
        sys.exit("Existing installation or partial setup. Inspect before upgrading. No overwrite.")
    body = "" if win else unit(ROOT,project,state,origin,a.watch,a.wiki)
    import socket
    with socket.socket() as probe:
        probe.bind(("127.0.0.1",8765))
    if win:
        pass
    elif mac:
        subprocess.run(["launchctl","print",f"gui/{os.getuid()}"],check=True,stdout=subprocess.DEVNULL)
    else:
        run("systemctl","--user","list-jobs","--no-pager")
    run(sys.executable,"-m","venv",".server")
    py = ROOT/(".server/Scripts/python.exe" if win else ".server/bin/python")
    offline = ["--no-index","--find-links=wheels"] if (ROOT/"wheels").is_dir() else []
    run(py,"-m","pip","install","--disable-pip-version-check",*offline,"-r","requirements-server.txt")
    run(py,"-m","pip","check")
    run(py,"-m","unittest","test_native","test_suite","test_pages","test_platform")
    run(py,"-B","try_wiki.py")
    state.mkdir(parents=True,mode=0o700)
    target.parent.mkdir(parents=True,exist_ok=True)
    if mac or win:
        cmd=[py,"-B",ROOT/"suite.py","--project",project,"--state",state,"serve","--origin",origin]
        if a.watch:
            cmd.append("--watch")
        if a.wiki:
            cmd.extend(["--wiki",a.wiki])
        if win:
            desktop.create_file(target,json.dumps([str(x) for x in cmd[3:]]).encode())
            windows_login("AgentWikiMCP",[py.with_name("pythonw.exe"),"-B",ROOT/"win_launch.py"])
        else:
            desktop.bootstrap("org.agentwiki.mcp",cmd,True)
    else:
        with target.open("x") as f:
            f.write(body)
        run("systemctl","--user","daemon-reload")
        run("systemctl","--user","enable","--now",UNIT)
    import time
    for attempt in range(15):
        time.sleep(1)
        try:
            with urlopen("http://127.0.0.1:8765/health",timeout=2) as res:
                if res.status == 200 and json.load(res).get("mode")=="markdown":
                    print("Local listener ready. Configure TLS. No credentials issued.")
                    return
        except OSError:
            pass
    sys.exit("Service not ready. Inspect the systemd user unit or macOS LaunchAgent.")


if __name__=="__main__":
    os.umask(0o077)
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("bundle").add_argument("dest",type=Path)
    sub.add_parser("install-wiki")
    sub.add_parser("plan")
    sub.add_parser("fetch").add_argument("dest",type=Path)
    sub.add_parser("doctor").add_argument("--project",type=Path)
    sub.add_parser("init").add_argument("project",type=Path)
    sub.add_parser("desktop").add_argument("--headless",action="store_true")
    common=argparse.ArgumentParser(add_help=False)
    s=common
    s.add_argument("--project",type=Path,required=True)
    s.add_argument("--origin",required=True)
    s.add_argument("--wiki",default="")
    s.add_argument("--watch",action="store_true")
    sub.add_parser("install",parents=[common])
    auto=sub.add_parser("auto",parents=[common])
    auto.add_argument("--new-project",action="store_true")
    auto.add_argument("--desktop",choices=["reuse","gui","headless"],default="reuse")
    a=p.parse_args()
    if a.cmd=="doctor":
        desktop.doctor(a.project)
        sys.exit(0)
    supported()
    if a.cmd=="plan":
        print(current(),*ASSETS[current()])
        sys.exit(0)
    if a.cmd=="fetch":
        a.dest.mkdir(parents=True,exist_ok=True)
        print(asset(a.dest))
        sys.exit(0)
    if hasattr(os,"geteuid") and os.geteuid()==0:
        sys.exit("Use a non-root project owner")
    if a.cmd=="init":
        desktop.init_project(a.project.expanduser().absolute())
    elif a.cmd=="desktop":
        desktop.desktop(a.headless)
    elif a.cmd=="bundle":
        bundle(a.dest)
    elif a.cmd=="install-wiki":
        install_wiki()
    else:
        if a.cmd=="auto":
            if a.desktop!="reuse":
                if a.desktop=="headless" and sys.platform!="linux":
                    sys.exit("Use --desktop gui on Windows/macOS")
                if not desktop.existing():
                    install_wiki()
            if a.new_project:
                desktop.init_project(a.project.resolve())
            if a.desktop!="reuse":
                desktop.desktop(a.desktop=="headless")
            a.watch=True
        install(a)
