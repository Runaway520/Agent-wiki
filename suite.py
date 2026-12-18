"""Single-project review console and stateless Streamable HTTP MCP."""
import argparse
import json
import logging
import os
from pathlib import Path
import re
import tempfile
import threading
import time
from urllib.parse import unquote, urlsplit

from flask import Flask, abort, jsonify, request, Response, send_file
import agent_wiki as aw
from library import Library, Vision
from wiki_pages import WikiLibrary, MIME, link

LIMIT = aw.MAX
VERSIONS = ("2025-03-26", "2025-06-18", "2025-11-25")


def rpc(lib, m):
    if not isinstance(m, dict) or m.get("jsonrpc") != "2.0" or not isinstance(m.get("method"), str):
        return jsonify(jsonrpc="2.0", id=None, error=dict(code=-32600,message="Invalid request")),400
    if "id" not in m:
        return "",202
    mid, method = m["id"], m["method"]
    params = m.get("params", {})
    def error(code, message):
        return jsonify(jsonrpc="2.0", id=mid, error=dict(code=code,message=message))
    if type(mid) not in (str,int) or not isinstance(params,dict):
        return error(-32602,"Invalid parameters")
    specs = dict(aw.SPECS)
    if isinstance(lib,WikiLibrary):
        for name,desc in {
            "search_knowledge":"Search approved LLM Wiki Markdown. Return path, line, section and version.",
            "search_images":"Find native Markdown images by alt, section or filename. Gallery membership alone does not prove which section the figure illustrates.",
            "get_image":"Return the exact SHA-256 checked file referenced by a published Markdown image. The Wiki media file may differ from the original source document."
        }.items():
            specs[name]=(desc,*specs[name][1:])
    if lib.vision:
        specs["search_visual"] = ("Semantic search of AI captions. Candidates only. Verify using get_context and get_image.",
                                  *aw.SPECS["search_images"][1:])
    if method == "initialize":
        v = params.get("protocolVersion")
        result = dict(protocolVersion=v if v in VERSIONS else VERSIONS[-1],
                      capabilities={"tools":{"listChanged":False}},
                      serverInfo=dict(name="agent-wiki", version="3.0.0"))
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = dict(tools=[dict(name=k,description=desc,inputSchema=dict(type="object",
            properties=props,required=req,additionalProperties=False),annotations=dict(readOnlyHint=True))
            for k,(desc,props,req) in specs.items()])
    elif method == "tools/call":
        try:
            name = params["name"]
            a = params.get("arguments",{})
            _,props,req = specs[name]
            aw.require(isinstance(a,dict) and set(req) <= a.keys() <= props.keys())
            if name.startswith("search_"):
                result = lib.search(name, a)
            else:
                aw.require(a["key"] in lib.active())
                result = lib.invoke(name,a) if isinstance(lib,WikiLibrary) else aw.invoke(lib.root,name,a)
        except Exception:
            result = dict(isError=True,content=[dict(type="text",text="Unavailable, unapproved or invalid request.")])
    else:
        return error(-32601,"Method not found")
    return jsonify(jsonrpc="2.0",id=mid,result=result)


def create(lib, origin, wiki=""):
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = LIMIT
    origin = origin.rstrip("/")
    u = urlsplit(origin)
    aw.require(u.hostname and not (u.username or u.password or u.path or u.fragment or u.query))
    aw.require(u.scheme == "https" or (u.scheme == "http" and u.hostname in ("127.0.0.1","localhost")))
    if wiki:
        w = urlsplit(wiki)
        aw.require(w.scheme == "https" and w.hostname and not (w.username or w.password or w.query or w.fragment))
    status = {"watch":"off","vision":"waiting" if lib.vision else "off"}

    @app.before_request
    def check():
        if request.headers.get("Origin", origin) != origin:
            abort(403)
        if request.path in ("/","/admin.js","/style.css","/health"):
            return
        auth = request.headers.get("Authorization","")
        role = lib.role(auth[7:]) if auth.startswith("Bearer ") else None
        if not role:
            return Response(status=401,headers={"WWW-Authenticate":"Bearer"})
        if role != ("reader" if request.path == "/mcp" else "admin"):
            abort(403)

    @app.after_request
    def protect(r):
        r.headers["Cache-Control"] = "no-store"
        r.headers["Content-Security-Policy"] = ("default-src 'self'; img-src 'self' blob:; "
            "base-uri 'none'; frame-ancestors 'none'; object-src 'none'; form-action 'none'")
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["Referrer-Policy"] = "no-referrer"
        return r

    @app.get("/health")
    def health():
        return {"ok":True,"mode":"markdown" if isinstance(lib,WikiLibrary) else "legacy"}

    @app.get("/")
    @app.get("/admin.js")
    @app.get("/style.css")
    def ui():
        return send_file(Path(__file__).parent/"console"/(request.path.strip("/") or "index.html"))

    @app.post("/mcp")
    def mcp():
        if request.headers.get("MCP-Protocol-Version", VERSIONS[-1]) not in VERSIONS:
            abort(400)
        if request.content_length is None or request.content_length > 65536:
            abort(413)
        if request.mimetype != "application/json":
            abort(415)
        try:
            m = json.loads(request.get_data())
        except (ValueError,RecursionError):
            return jsonify(jsonrpc="2.0",id=None,error=dict(code=-32700,message="Parse error")),400
        return rpc(lib,m)

    @app.get("/api/docs")
    def docs():
        return dict(docs=list(lib.active(False).values()),wiki=wiki,status=status,errors=lib.failures)

    @app.post("/api/upload")
    def upload():
        if isinstance(lib,WikiLibrary):
            abort(405)
        name = unquote(request.headers.get("X-Filename",""))
        if not re.fullmatch(r'[^/\\:*?"<>|\x00-\x1f]{1,120}\.docx',name,re.I) or name.startswith((".", "~")):
            abort(400)
        try:
            with tempfile.TemporaryDirectory(dir=lib.state) as d:
                p = Path(d)/name
                p.write_bytes(request.get_data())
                return dict(key=lib.upload(p))
        except Exception:
            return {"error":"检查 DOCX 格式、大小、内嵌图片及项目权限。"},422

    @app.post("/api/release/<key>")
    def release(key):
        try:
            lib.release(key,request.get_json()["live"])
            return dict(ok=True)
        except Exception:
            abort(400)

    @app.get("/api/review/<key>")
    def review(key):
        if key not in lib.active(False):
            abort(404)
        return dict(blocks=list(aw.contexts((lib.load_page(key,False) if isinstance(lib,WikiLibrary) else aw.load(lib.root,key)))))

    @app.get("/api/image/<key>/<int:number>")
    def image(key,number):
        if key not in lib.active(False):
            abort(404)
        b = aw.pick((lib.load_page(key,False) if isinstance(lib,WikiLibrary) else aw.load(lib.root,key)),[number])[0]
        if "sha256" not in b:
            abort(404)
        if isinstance(lib,WikiLibrary):
            return Response(lib.original(b),mimetype=MIME[Path(b["path"]).suffix.lower()])
        return Response(aw.original(lib.root,b),mimetype="image/png" if b["ext"]==".png" else "image/jpeg")

    def loop(label, fn, seconds):
        while True:
            try:
                fn()
                status[label] = "ok"
            except Exception as e:
                logging.warning("%s failed (%s)",label,type(e).__name__)
                status[label] = "error"
            time.sleep(seconds)

    def workers(watch):
        for name,fn,delay,on in [("watch",lib.scan,10,watch),("vision",lib.enrich,60,lib.vision)]:
            if on:
                status[name] = "waiting"
                threading.Thread(target=loop,args=(name,fn,delay),daemon=True).start()
    app.workers = workers
    return app


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--project",type=Path,required=True)
    p.add_argument("--state",type=Path,required=True)
    sub = p.add_subparsers(dest="cmd",required=True)
    issue = sub.add_parser("issue")
    issue.add_argument("role",choices=("admin","reader"))
    issue.add_argument("name")
    sub.add_parser("revoke").add_argument("name")
    sub.add_parser("scan")
    for cmd in ("release","withdraw"):
        sub.add_parser(cmd).add_argument("key")
    ref=sub.add_parser("link")
    ref.add_argument("page")
    ref.add_argument("media")
    ref.add_argument("--after",type=int,required=True)
    ref.add_argument("--alt",required=True)
    ref.add_argument("--expect",required=True)
    run = sub.add_parser("serve")
    run.add_argument("--port",type=int,default=8765)
    run.add_argument("--watch",action="store_true")
    run.add_argument("--origin",default=os.getenv("AW_ORIGIN"))
    run.add_argument("--wiki",default=os.getenv("AW_WIKI_URL",""))
    a = p.parse_args()
    lib = WikiLibrary(a.project,a.state,Vision() if a.cmd=="serve" and os.getenv("AW_ENABLE_VISION")=="1" else None)
    if a.cmd=="issue":
        print(lib.issue(a.name,a.role))
    elif a.cmd=="revoke":
        with lib.db() as d:
            d.execute("DELETE FROM users WHERE name=?",(a.name,))
    elif a.cmd=="scan":
        lib.scan()
        print(json.dumps(dict(pages=list(lib.active(False).values()),errors=lib.failures),ensure_ascii=False))
        if lib.failures:
            raise SystemExit(2)
    elif a.cmd in ("release","withdraw"):
        lib.release(a.key,a.cmd=="release")
    elif a.cmd=="link":
        link(lib.root,a.page,a.media,a.after,a.alt,a.expect)
        print(lib.register(a.page))
    else:
        from waitress import serve
        app = create(lib,a.origin or f"http://127.0.0.1:{a.port}",a.wiki)
        lib.scan()
        app.workers(a.watch)
        serve(app,host="127.0.0.1",port=a.port,threads=6,max_request_body_size=LIMIT+1,
              expose_tracebacks=False,clear_untrusted_proxy_headers=True)


if __name__ == "__main__":
    main()
