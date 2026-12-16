"""Fresh install only. Downloads configuration, never runs upstream scripts."""
import json, os, re, secrets, subprocess, sys, urllib.request
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
os.umask(0o077)
def exclusive(path, body):
    with open(path, "x", encoding="utf-8") as f:
        f.write(body)
def fetch(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read().decode("utf-8")
def init():
    tag=json.loads(fetch("https://api.github.com/repos/immich-app/immich/releases/latest"))["tag_name"]
    if not re.fullmatch(r"v\d+\.\d+\.\d+",tag):
        raise SystemExit("Unexpected release tag, verify upstream")
    base=f"https://github.com/immich-app/immich/releases/download/{tag}/"
    compose,env=fetch(base+"docker-compose.yml"),fetch(base+"example.env")
    for name,val in {"IMMICH_VERSION":tag,"DB_PASSWORD":secrets.token_hex(28),
                     "DB_DATA_LOCATION":"./postgres","UPLOAD_LOCATION":"./library"}.items():
        env,n=re.subn("^"+name+"=.*$",name+"="+val,env,flags=re.M)
        if n!=1: raise SystemExit("Inspect changed upstream file: "+name)
    if any(Path(p).exists() for p in ("upstream.yml",".env","postgres","library")):
        raise SystemExit("Existing installation detected. Refusing to overwrite.")
    exclusive("upstream.yml",compose)
    exclusive(".env",env.rstrip()+"\n")
    print("Immich",tag,"saved. Review upstream.yml and data locations before starting.")
def start(use_mcp):
    cmd=["docker","compose","-p","presales","-f","upstream.yml","-f","local.yml"]
    if use_mcp: cmd+=["-f","mcp.yml"]
    data=json.loads(subprocess.check_output(cmd+["config","--format","json"]))
    allowed={"immich-server":(2283,2283)}
    if use_mcp: allowed["image-mcp"]=(5050,5000)
    seen={}
    for name,svc in data["services"].items():
        if svc.get("network_mode")=="host": raise SystemExit("Host networking rejected")
        for p in svc.get("ports",[]):
            if name in seen or p.get("host_ip")!="127.0.0.1":
                raise SystemExit("Unexpected port exposure: "+name)
            seen[name]=(int(p["published"]),int(p["target"]))
    if seen!=allowed: raise SystemExit("Review port mapping before continuing")
    subprocess.run(cmd+["up","-d"],check=True)
def bridge():
    if Path("key.env").exists(): raise SystemExit("Existing key.env. Use start instead.")
    image="ghcr.io/barryw/immichmcp:latest"
    subprocess.run(["docker","pull",image],check=True)
    pinned=subprocess.check_output(["docker","image","inspect",image,"--format","{{index .RepoDigests 0}}"],text=True).strip()
    if not re.fullmatch(r"ghcr.io/barryw/immichmcp@sha256:[0-9a-f]{64}",pinned):
        raise SystemExit("Inspect image digest manually")
    import getpass
    if not sys.stdin.isatty(): raise SystemExit("Run interactively")
    key=getpass.getpass("Immich read-only API key: ").strip()
    if not re.fullmatch(r"[A-Za-z0-9_./+=-]{16,512}",key): raise SystemExit("Check API key format")
    exclusive("key.env","IMMICH_API_KEY="+key+"\n")
    # Do not put the bridge secret in the .env shared with the ML container.
    with open(".env","a") as f: f.write("\nMCP_IMAGE="+pinned+"\n")
    print("Pinned",pinned)
def issue(name):
    if not re.fullmatch(r"[a-z][a-z0-9_-]{1,31}",name): raise SystemExit("Invalid staff alias")
    target=Path("/etc/nginx/image-wiki-users")/(name+".map")
    token=secrets.token_hex(32)
    if target.exists() or Path(name+".token").exists(): raise SystemExit("Alias already issued")
    exclusive(name+".token",token+"\n")
    exclusive(target,f'"Bearer {token}" {name};\n')
    print("Deliver",name+".token","privately. Check and reload Nginx.")
if __name__=="__main__":
    mode=sys.argv[1] if len(sys.argv)>1 else ""
    if mode=="init": init()
    elif mode=="photos": start(False)
    elif mode=="bridge": bridge()
    elif mode=="start": start(True)
    elif mode=="issue" and len(sys.argv)==3: issue(sys.argv[2])
    else: raise SystemExit("setup.py init | photos | bridge | start | issue <staff_alias>")
