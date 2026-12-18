"""Optional desktop provisioning. Keep the native app and MCP independently restartable."""
import json
import os
from pathlib import Path
import platform
import plistlib
import secrets
import shutil
import socket
import string
import subprocess
import sys
import tempfile


def run(*args, **kw):
    return subprocess.run(args,check=True,**kw)


def existing():
    if sys.platform=="win32":
        from platform_install import windows_existing
        return windows_existing()
    if sys.platform=="darwin":
        return next((p for p in [Path.home()/"Applications/LLM Wiki.app",Path("/Applications/LLM Wiki.app")] if p.exists()),None)
    return shutil.which("llm-wiki")


def create_file(p,data,mode=0o600):
    p.parent.mkdir(parents=True,exist_ok=True)
    with os.fdopen(os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,mode),"wb") as f:
        f.write(data)


def mac_install(dmg):
    target=Path.home()/"Applications/LLM Wiki.app"
    if existing():
        raise SystemExit("Reuse the existing Wiki")
    with tempfile.TemporaryDirectory() as d:
        run("hdiutil","attach","-readonly","-nobrowse","-mountpoint",d,dmg)
        try:
            src,=Path(d).glob("*.app")
            run("codesign","--verify","--deep","--strict",src)
            run("spctl","--assess","--type","execute",src)
            target.parent.mkdir(parents=True,exist_ok=True)
            run("ditto",src,target)
        finally:
            run("hdiutil","detach",d)


def launch_agent(label,cmd,keep=False):
    return plistlib.dumps(dict(Label=label,ProgramArguments=[str(x) for x in cmd],
        RunAtLoad=True,KeepAlive=keep,ThrottleInterval=10,Umask=63))


def bootstrap(label,cmd,keep=False):
    domain=f"gui/{os.getuid()}"
    run("launchctl","print",domain,stdout=subprocess.DEVNULL)
    job=Path.home()/"Library/LaunchAgents"/(label+".plist")
    create_file(job,launch_agent(label,cmd,keep))
    run("launchctl","bootstrap",domain,job)


def check_port(port):
    with socket.socket() as s:
        s.bind(("127.0.0.1",port))


def doctor(project):
    osname=platform.system()
    packages=["python3","pip3","git"]
    if osname=="Linux":
        packages+=["systemctl","llm-wiki","tigervncserver","tigervncpasswd","openbox","websockify"]
    elif osname=="Windows":
        packages+=["msiexec","py"]
    elif osname=="Darwin":
        packages+=["launchctl","hdiutil","open","spctl"]
    report={"system":osname,"arch":platform.machine(),"python":platform.python_version(),
            "wikiInstalled":bool(existing()),"tools":{x:bool(shutil.which(x)) for x in packages},
            "desktopSession":bool(os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")) if osname=="Linux" else "check GUI login",
            "localPortsFree":{}}
    for port in (8765,5909,6080):
        try:
            check_port(port)
            report["localPortsFree"][port]=True
        except OSError:
            report["localPortsFree"][port]=False
    if project:
        report["project"]={x:(project/x).exists() for x in ["schema.md","purpose.md","wiki","raw/sources"]}
    print(json.dumps(report,indent=2))


def init_project(p):
    """A small compatible project skeleton for 'Open existing project'. No fabricated knowledge."""
    p.mkdir(parents=True,exist_ok=False)
    for d in ("raw/sources","raw/assets","wiki/sources","wiki/entities","wiki/concepts",
              "wiki/queries","wiki/comparisons","wiki/synthesis","wiki/media"):
        (p/d).mkdir(parents=True)
    data={"schema.md":"# Wiki 编写规则\n来源摘要放在 wiki/sources，实体放在 wiki/entities，概念放在 wiki/concepts。保留原文件名、版本、来源和适用范围。概念页用双向链接关联来源页。保留和核实已有 Markdown 图片链接，不猜测文件名或配图。更新 wiki/index.md 与 wiki/log.md。\n",
          "purpose.md":"# 项目用途\n依据项目中已获授权的资料回答问题。证据不足时列出待确认项，区分现行版本和历史记录。\n",
          "wiki/index.md":"# 目录\n","wiki/log.md":"# 变更记录\n","wiki/overview.md":"# 概览\n"}
    for path,body in data.items():
        create_file(p/path,body.encode())


def desktop(headless):
    exe=existing()
    if not exe:
        raise SystemExit("LLM Wiki not found. Locate it before installing a second copy.")
    if sys.platform=="darwin":
        if headless:
            raise SystemExit("Use an authorized macOS GUI session")
        bootstrap("org.agentwiki.desktop",["/usr/bin/open","-a",exe])
        return
    if sys.platform=="win32":
        if headless:
            raise SystemExit("Use a Windows GUI session")
        from platform_install import windows_login
        windows_login("AgentWikiDesktop",[exe])
        return
    if not headless:
        if not (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
            raise SystemExit("No GUI session")
        create_file(Path.home()/".config/autostart/agent-wiki-desktop.desktop",
                    ('[Desktop Entry]\nType=Application\nName=LLM Wiki\nExec="'+exe+'"\n').encode())
        subprocess.Popen([exe],start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return
    home=Path.home()
    d=home/".local/state/agent-wiki-desktop"
    if any(c in str(d)+exe for c in '"$%\n\\'):
        raise SystemExit("Unsupported home or executable path")
    for cmd in ["tigervncserver","tigervncpasswd","websockify","openbox","dbus-run-session"]:
        if not shutil.which(cmd):
            raise SystemExit("Missing "+cmd)
    if not Path("/usr/share/novnc/vnc.html").is_file():
        raise SystemExit("Missing /usr/share/novnc/vnc.html")
    for port in (5909,6080):
        check_port(port)
    if Path("/tmp/.X11-unix/X9").exists() or Path("/tmp/.X9-lock").exists():
        raise SystemExit("Display :9 occupied. Do not remove another session's lock.")
    run("systemctl","--user","list-jobs","--no-pager")
    d.mkdir(parents=True,mode=0o700,exist_ok=False)
    secret=("".join(secrets.choice(string.ascii_letters+string.digits) for _ in range(8))+"\n").encode()
    encrypted=run("tigervncpasswd","-f",input=secret,stdout=subprocess.PIPE).stdout
    if not encrypted:
        raise SystemExit("Password creation failed")
    create_file(d/"passwd",encrypted)
    create_file(d/"initial-password",secret)
    create_file(d/"session",('#!/bin/sh\nunset SESSION_MANAGER DBUS_SESSION_BUS_ADDRESS\n'
        'openbox &\nexec dbus-run-session -- "'+exe+'"\n').encode(),0o700)
    units=home/".config/systemd/user"
    for name,cmd in {
      "aw-desktop":f'tigervncserver :9 -fg -localhost yes -SecurityTypes VncAuth -PasswordFile "{d}/passwd" -geometry 1600x1000 -xstartup "{d}/session"',
      "aw-browser":"websockify --web=/usr/share/novnc 127.0.0.1:6080 127.0.0.1:5909"
    }.items():
        create_file(units/(name+".service"),("[Unit]\nDescription="+name+
           "\n[Service]\nUMask=0077\nExecStart="+cmd+
           "\nRestart=on-failure\nRestartSec=10\n[Install]\nWantedBy=default.target\n").encode())
    run("systemctl","--user","daemon-reload")
    run("systemctl","--user","enable","--now","aw-desktop","aw-browser")
    print("Verify loopback ports 5909/6080. Use a private tunnel and protect the VNC credential.")
