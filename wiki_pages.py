"""Read native Wiki Markdown. Only a reviewed page version can authorize a media file."""
import base64
import html
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import os
import tempfile
from urllib.parse import quote, unquote
import agent_wiki as aw
from library import Library

IMG = re.compile(r'(?<!\\)!\[((?:\\.|[^\]\\])*)\]\((<[^>]+>|(?:[^()\n]|\([^()\n]*\))+)\)')
MIME = {".png":"image/png",".jpg":"image/jpeg",".jpeg":"image/jpeg",".webp":"image/webp",".gif":"image/gif"}
MARK = "<!-- llm-wiki:embedded-images -->"


def page_path(rel):
    p = PurePosixPath(rel)
    aw.require(rel == p.as_posix() and p.parts[:1] == ("wiki",) and p.parts[1:2] != ("media",)
               and p.suffix == ".md" and not any(x.startswith(".") for x in p.parts)
               and not any(c in rel for c in "\\:\r\n\0"))
    return rel


def media_path(page, url):
    src = unquote(html.unescape(url.strip().removeprefix("<").removesuffix(">")))
    aw.require(not any(c in src for c in "\\:\r\n\0?#") and not src.startswith("/"))
    if src.startswith("media/"):
        src = "wiki/" + src
    else:
        src = posixpath.join(posixpath.dirname(page),src)
    path = posixpath.normpath(src)
    aw.require(path.startswith("wiki/media/") and not any(t.startswith(".") for t in path.split("/")))
    aw.require(PurePosixPath(path).suffix.lower() in MIME)
    return path


def checked(root, path):
    aw.require(media_path("wiki/page.md", quote(path[5:],safe="/")) == path)
    raw = aw.read(root,path)
    ext = Path(path).suffix.lower()
    aw.require((ext==".png" and raw.startswith(b"\x89PNG\r\n\x1a\n")) or
               (ext in (".jpeg",".jpg") and raw.startswith(b"\xff\xd8\xff")) or
               (ext==".gif" and raw.startswith((b"GIF87a",b"GIF89a"))) or
               (ext==".webp" and raw[:4]==b"RIFF" and raw[8:12]==b"WEBP"))
    return raw


def parse(rel, raw):
    """Line-based subset emitted by LLM Wiki. Preserve Markdown lines and table cells."""
    lines = raw.decode("utf-8-sig").splitlines()
    front = bool(lines and lines[0].strip()=="---")
    fence = None
    gallery = False
    comment = False
    blocks = []
    for n,line in enumerate(lines,1):
        s = line.strip()
        if front:
            if n > 1 and s in ("---","..."):
                front = False
            continue
        if fence:
            if s.startswith(fence):
                fence = None
            continue
        if s.startswith(("~~~","```")):
            fence = s[:3]
            continue
        if s == MARK:
            gallery = not gallery
            continue
        if comment or "<!--" in s:
            comment = "-->" not in s
            continue
        if not s or line.startswith(("    ","\t")):
            continue
        visible = re.sub(r"\x60[^\x60]*\x60","",s)
        h = re.match(r"^(#{1,6})\s+(.+)",s)
        if h:
            blocks.append(dict(heading=h[2],level=len(h[1]),pos=n))
        elif s.startswith("|") and s.endswith("|"):
            cells = [v.strip().replace(r"\|","|") for v in re.split(r"(?<!\\)\|",s[1:-1])]
            if not all(re.fullmatch(r":?-+:?",v) for v in cells):
                if blocks and "rows" in blocks[-1] and blocks[-1]["end"]>=n-2:
                    blocks[-1]["rows"].append(cells)
                    blocks[-1]["end"]=n
                else:
                    blocks.append(dict(rows=[cells],pos=n,end=n))
        elif IMG.sub("",s).strip():
            blocks.append(dict(text=s,pos=n))
        for m in IMG.finditer(visible):
            url = re.sub(r'\s+"[^"]*"$',"",m[2])
            if url.startswith(("http://","https://","data:")):
                continue
            path = media_path(rel,url)
            blocks.append(dict(path=path,alt=m[1],pos=n,gallery=gallery))
    aw.require(not front and not gallery and blocks)
    return blocks


def inspect(root,rel):
    raw = aw.read(root,page_path(rel))
    blocks = parse(rel,raw)
    images = {}
    for b in blocks:
        if "path" in b:
            path=b["path"]
            if path not in images:
                images[path]=aw.digest(checked(root,path))
            b["sha256"]=images[path]
    sha=aw.digest(raw)
    key="aw-"+aw.digest(aw.encode([rel,sha,images]))
    return key, dict(source=rel,docSha256=sha,blocks=blocks),images


def link(root,rel,path,line,alt,expected):
    """Explicit editorial action. Never write as a side effect of scanning."""
    raw=aw.read(root,page_path(rel))
    aw.require(aw.digest(raw)==expected and alt.strip() and not re.search(r"[\[\]\\\r\n<>]",alt))
    checked(root,path)
    lines=raw.decode("utf-8").splitlines(keepends=True)
    aw.require(1<=line<=len(lines))
    url=quote(posixpath.relpath(path,posixpath.dirname(rel)),safe="/")
    ref=f"![{alt}]({url})"
    aw.require(ref not in raw.decode())
    lines.insert(line,"\n"+ref+"\n\n")
    data="".join(lines).encode()
    aw.require(len(data)<=aw.MAX and any(x.get("path")==path and x["pos"]==line+2 and not x["gallery"]
               for x in parse(rel,data)))
    dest=aw.location(root,rel)
    with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as f:
        f.write(data)
    try:
        os.chmod(f.name,dest.stat().st_mode & 0o777)
        aw.require(aw.read(root,rel)==raw)
        os.replace(f.name,dest)
    finally:
        Path(f.name).unlink(missing_ok=True)


class WikiLibrary(Library):
    native=True

    def __init__(self,project,state,vision=None):
        super().__init__(project,state,vision)
        self.wiki=aw.location(self.root,"wiki")
        aw.require(self.wiki.is_dir())
        with self.db() as d:
            d.execute("""CREATE TABLE IF NOT EXISTS pages(path TEXT PRIMARY KEY, key TEXT UNIQUE,
                stamp TEXT, refs TEXT, blocks INTEGER, images INTEGER, live INTEGER DEFAULT 0)""")

    def valid(self,row):
        try:
            return self.stamp(row["path"])==row["stamp"] and all(
                self.stamp(p)==meta[0] for p,meta in json.loads(row["refs"]).items())
        except (ValueError,OSError):
            return False

    def register(self,rel):
        with self.lock:
            page_path(rel)
            before=self.stamp(rel)
            key,doc,images=inspect(self.root,rel)
            refs={p:[self.stamp(p),v] for p,v in images.items()}
            aw.require(self.stamp(rel)==before)
            count=sum("sha256" in b for b in doc["blocks"])
            with self.db() as d:
                d.execute("""INSERT INTO pages VALUES(?,?,?,?,?,?,0)
                    ON CONFLICT(path) DO UPDATE SET key=excluded.key,stamp=excluded.stamp,
                    refs=excluded.refs,blocks=excluded.blocks,images=excluded.images,
                    live=CASE WHEN pages.key=excluded.key THEN pages.live ELSE 0 END""",
                    (rel,key,before,json.dumps(refs),len(doc["blocks"]),count))
            return key

    def scan(self):
        with self.lock:
            errors={}
            with self.db() as d:
                known={r["path"]:r for r in d.execute("SELECT * FROM pages")}
            for p in self.wiki.rglob("*.md"):
                rel=p.relative_to(self.root).as_posix()
                if rel.startswith("wiki/media/") or any(k.startswith(".") for k in p.relative_to(self.root).parts):
                    continue
                old=known.pop(rel,None)
                if old and self.valid(old):
                    continue
                try:
                    self.register(rel)
                except (ValueError,OSError) as e:
                    errors[rel]=type(e).__name__
                    with self.db() as d:
                        d.execute("DELETE FROM pages WHERE path=?",(rel,))
            with self.db() as d:
                d.executemany("DELETE FROM pages WHERE path=?",[(k,) for k in known])
            self.failures=errors

    def active(self,live=True):
        with self.db() as d:
            rows=d.execute("SELECT * FROM pages WHERE live>=? ORDER BY path",(int(live),)).fetchall()
        return {r["key"]:dict(key=r["key"],path=r["path"],title=r["path"],live=r["live"],
            blocks=r["blocks"],images=r["images"]) for r in rows if self.valid(r)}

    def release(self,key,live):
        aw.require(type(live) is bool)
        with self.lock,self.db() as d:
            row=d.execute("SELECT * FROM pages WHERE key=?",(key,)).fetchone()
            aw.require(row and (not live or (self.valid(row) and inspect(self.root,row["path"])[0]==key)))
            d.execute("UPDATE pages SET live=? WHERE key=?",(live,key))

    def load_page(self,key,reader=True):
        with self.db() as d:
            r=d.execute("SELECT * FROM pages WHERE key=? AND live>=?",(key,int(reader))).fetchone()
        aw.require(r and self.valid(r))
        rel=r["path"]
        raw=aw.read(self.root,page_path(rel))
        refs={p:meta[1] for p,meta in json.loads(r["refs"]).items()}
        sha=aw.digest(raw)
        aw.require(key=="aw-"+aw.digest(aw.encode([rel,sha,refs])))
        blocks=parse(rel,raw)
        for b in blocks:
            if "path" in b:
                b["sha256"]=refs[b["path"]]
                ext=Path(b["path"]).suffix.lower()
                b["ext"]=".jpg" if ext==".jpeg" else ext
        return dict(source=rel,docSha256=sha,blocks=blocks)

    def original(self,b):
        data=checked(self.root,b["path"])
        aw.require(aw.digest(data)==b["sha256"])
        return data

    def invoke(self,name,a):
        key=a["key"]
        doc=self.load_page(key)
        meta=dict(key=key,source=doc["source"],docSha256=doc["docSha256"])
        if name=="get_materials":
            return aw.response(dict(meta,blocks=aw.pick(doc,a["numbers"])))
        n=a["number"]
        b=aw.pick(doc,[n])[0]
        if name=="get_context":
            radius=a.get("radius",2)
            aw.require(type(radius) is int and 0<=radius<=10)
            return aw.response(dict(meta,blocks=[x for x in aw.contexts(doc) if abs(x["number"]-n)<=radius]))
        aw.require(name=="get_image")
        data=self.original(b)
        result=aw.response(dict(meta,block=b))
        result["content"].append(dict(type="image",mimeType=MIME[Path(b["path"]).suffix.lower()],
                                      data=base64.b64encode(data).decode()))
        return result

    def search(self,name,a):
        q,off=a["query"],a.get("offset",0)
        aw.require(isinstance(q,str) and 0<len(q.strip())<=200 and type(off) is int and 0<=off<=1000000)
        visual=name=="search_visual"
        if visual:
            v=self.vision.embedding(q)
        hits=[]
        for k in [a["key"]] if "key" in a else self.active():
            doc=self.load_page(k)
            blocks=list(aw.contexts(doc))
            for i,b in enumerate(blocks):
                image="sha256" in b
                if image!=(name!="search_knowledge"):
                    continue
                text=b.get("heading") or b.get("text") or str(b.get("rows",""))
                if image:
                    near=blocks[max(0,i-2):i+3] if not b["gallery"] else []
                    text=" ".join([doc["source"],b["section"],b["alt"]]+[
                        c.get("text","") for c in near if c["section"]==b["section"]])
                item=dict(source=doc["source"],key=k,number=i+1,line=b["pos"],section=b["section"][:300],
                          kind="image" if image else "table" if "rows" in b else "text")
                if image:
                    item.update(alt=b["alt"][:250],gallery=b["gallery"],sha256=b["sha256"])
                pos=text.casefold().find(q.casefold())
                if visual:
                    with self.db() as d:
                        row=d.execute("SELECT caption,vec FROM captions WHERE sha=? AND model=?",
                                      (b["sha256"],self.vision.version)).fetchone()
                    if not row:
                        continue
                    w=json.loads(row["vec"])
                    aw.require(len(w)==len(v))
                    item.update(aiCaption=row["caption"],score=sum(x*y for x,y in zip(v,w)))
                elif pos<0:
                    continue
                elif off:
                    off-=1
                    continue
                elif len(hits)==20:
                    return aw.response(dict(hits=hits,nextOffset=a.get("offset",0)+20))
                start=max(0,pos-64)
                hits.append(dict(item,excerpt=text[start:start+220]))
        if visual:
            hits.sort(key=lambda h:-h["score"])
            return aw.response(dict(hits=hits[off:off+20],nextOffset=off+20 if len(hits)>off+20 else None))
        return aw.response(dict(hits=hits,nextOffset=None))
