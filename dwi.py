"""Batch DOCX import, Wiki source retrieval and evidence-based Word assembly."""
import argparse
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import urllib.error
import zipfile
from contextlib import nullcontext
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.text.paragraph import Paragraph
from docx.table import Table

from bridge import MAX, Wiki, endpoint, env, session


def sha(b):
    return hashlib.sha256(b).hexdigest()


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def safe_write(dest, data):
    """Do not overwrite a different source, image, or report."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_symlink():
        raise ValueError("Refuse symlink")
    if dest.exists():
        if dest.read_bytes() != data:
            raise FileExistsError("Conflicting output. Use a fresh directory.")
        return
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as f:
        f.write(data)
    tmp = Path(f.name)
    try:
        os.link(tmp, dest)
    finally:
        tmp.unlink(missing_ok=True)


def image_type(b):
    if len(b) > MAX:
        raise ValueError("Image exceeds 16 MiB")
    if b.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if b.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    raise ValueError("Expected PNG/JPEG")


def extract(path):
    if path.stat().st_size > 128 * 1024**2:
        raise ValueError("DOCX exceeds 128 MiB")
    content = path.read_bytes()
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        if len(z.infolist()) > 5000 or sum(x.file_size for x in z.infolist()) > 256 * 1024**2:
            raise ValueError("Oversized DOCX archive")
    doc = Document(io.BytesIO(content))
    blocks, pictures, headings = [], {}, {}
    for pos, node in enumerate(doc.element.body, 1):
        if node.tag == qn("w:p"):
            p = Paragraph(node, doc)
            text = p.text.strip()
            m = re.match(r"^(?:Heading|标题)\s*([1-9])$", p.style.name or "", re.I)
            if text and m:
                level = int(m[1])
                headings = {k: v for k, v in headings.items() if k < level}
                headings[level] = text
                blocks.append({"heading": text, "level": level, "pos": pos})
            elif text:
                blocks.append({"text": text, "pos": pos})
        elif node.tag == qn("w:tbl"):
            table = Table(node, doc)
            rows = [[c.text.strip() for c in row.cells] for row in table.rows]
            if rows:
                blocks.append({"rows": rows, "pos": pos})
        else:
            continue
        for blip in node.xpath(".//a:blip"):
            rid = blip.get(qn("r:embed"))
            if not rid or doc.part.rels[rid].is_external:
                raise ValueError("Linked image cannot be verified")
            part = doc.part.related_parts[rid]
            raw = part.blob
            ext = image_type(raw)
            digest = sha(raw)
            pictures[digest] = raw
            blocks.append({"sha256": digest, "ext": ext, "section": " / ".join(headings.values()),
                           "part": str(part.partname), "pos": pos})
    if not blocks:
        raise ValueError("No supported body content")
    return {"source": path.name, "docSha256": sha(content), "blocks": blocks}, pictures


def escape(s):
    return (s.replace("&", "&amp;").replace("|", "&#124;").replace("<", "&lt;")
            .replace("\n", "&#10;").replace("\r", "&#13;"))


def unescape(s):
    return (s.replace("&#10;", "\n").replace("&#13;", "\r").replace("&lt;", "<")
            .replace("&#124;", "|").replace("&amp;", "&"))


def markdown(record):
    lines = ["# " + escape(record["source"]), "DOCX SHA256 " + record["docSha256"]]
    for i, b in enumerate(record["blocks"], 1):
        kind = next(key for key in ("heading", "text", "rows", "sha256") if key in b)
        lines += ["", f"<!--dwi {kind} {b['pos']} {b.get('level', 0)}-->"]
        if kind == "heading":
            lines.append("#" * min(6, b["level"] + 1) + " " + escape(b["heading"]))
        elif kind == "text":
            lines.append(escape(b["text"]))
        elif kind == "rows":
            count = max(map(len, b["rows"]))
            for j, row in enumerate(b["rows"]):
                lines.append("| " + " | ".join(escape(v) for v in row + [""]*(count-len(row))) + " |")
                if not j:
                    lines.append("|" + "---|" * count)
        else:
            lines += ["### 配图 " + str(i) + " " + escape(b["section"]),
                      "Immich assetId " + b["assetId"], "SHA256 " + b["sha256"],
                      "Word " + escape(b["part"]), "Format " + b["ext"]]
    return ("\n".join(lines) + "\n").encode("utf8")


def parse_source(raw):
    pieces = raw.decode("utf8").removesuffix("\n").split("\n\n<!--dwi ")
    source, doc_sha = pieces.pop(0).split("\n")
    blocks = []
    for piece in pieces:
        marker, value = piece.split("-->\n", 1)
        kind, pos, level = marker.split()
        b = {"pos": int(pos)}
        if kind == "text":
            b["text"] = unescape(value)
        elif kind == "heading":
            b.update(heading=unescape(value.split(" ", 1)[1]), level=int(level))
        elif kind == "rows":
            b["rows"] = [[unescape(v) for v in line[2:-2].split(" | ")]
                         for j, line in enumerate(value.split("\n")) if j != 1]
        elif kind == "sha256":
            section, asset, digest, part, ext = value.split("\n")
            b.update(section=unescape(section.split(" ", 3)[3]),
                     assetId=asset.removeprefix("Immich assetId "),
                     sha256=digest.removeprefix("SHA256 "),
                     part=unescape(part.removeprefix("Word ")), ext=ext.removeprefix("Format "))
        else:
            raise ValueError("Unknown block")
        blocks.append(b)
    doc = {"source": unescape(source[2:]), "docSha256": doc_sha.removeprefix("DOCX SHA256 "),
           "blocks": blocks}
    if markdown(doc) != raw:
        raise ValueError("Source format changed")
    return doc


def batch(src, root, online=False):
    files = ([src] if src.is_file() else sorted(
        p for p in src.rglob("*") if p.is_file() and p.suffix.lower() == ".docx"
        and not p.name.startswith("~$") and not p.is_symlink()))
    if not files:
        raise ValueError("No input DOCX")
    scope = ("immich:" + env("LIBRARY_ID") + ":" + endpoint("IMMICH_MCP_URL")
             if online else "offline")
    root.mkdir(parents=True, exist_ok=True)
    safe_write(root / ".scope", sha(scope.encode()).encode())
    with session(upload=True) if online else nullcontext() as client:
        for path in files:
            if path.stat().st_size > 128 * 1024**2:
                raise ValueError("DOCX exceeds 128 MiB")
            tag = sha(path.name.encode() + b"\0" + path.read_bytes())
            done = root / "processed" / tag
            if done.exists():
                old = done.read_text(encoding="utf8")
                source = markdown(load_index(root, old))
                safe_write(root / "sources" / (old + ".md"), source)
                print(old, "unchanged")
                continue
            record, pictures = extract(path)
            if tag != sha(path.name.encode() + b"\0" + path.read_bytes()):
                raise ValueError("Input changed during import")
            for b in record["blocks"]:
                if "sha256" not in b:
                    continue
                h = b["sha256"]
                cache = root / "assets" / (h + ".id")
                if cache.exists():
                    aid = cache.read_text(encoding="utf8")
                else:
                    if online:
                        aid = client.upload(pictures[h], h + b["ext"])
                    else:
                        aid = "local-" + h
                        safe_write(root / "images" / (h + b["ext"]), pictures[h])
                    safe_write(cache, aid.encode())
                b["assetId"] = aid
            data = dump(record).encode("utf8")
            key = "dwi-" + sha(markdown(record))
            safe_write(root / "manifests" / (key + ".json"), data)
            safe_write(root / "sources" / (key + ".md"), markdown(record))
            safe_write(done, key.encode())
            print(key, "blocks", len(record["blocks"]), "unique images", len(pictures))


def load_index(root, key):
    if not re.fullmatch(r"dwi-[a-f0-9]{64}", key):
        raise ValueError("Bad index key")
    data = (root / "manifests" / (key + ".json")).read_bytes()
    if key != "dwi-" + sha(markdown(json.loads(data))):
        raise ValueError("Manifest checksum mismatch")
    return json.loads(data)


def publish(root, dest):
    if dest.resolve().parts[-2:] != ("raw", "sources") or not dest.is_dir():
        raise ValueError("Choose an existing project raw/sources directory")
    if (root / ".scope").read_text() == sha(b"offline"):
        raise ValueError("Cannot publish offline image IDs")
    sources = sorted((root / "sources").glob("dwi-*.md"))
    if not sources:
        raise ValueError("No sources")
    for src in sources:
        data = markdown(load_index(root, src.stem))
        if src.read_bytes() != data:
            raise ValueError("Index mismatch")
        safe_write(dest / src.name, data)
        print("raw/sources/" + src.name)


def check_wiki(key, wiki=None):
    actual = (wiki or Wiki()).read("raw/sources/" + key + ".md")
    raw = actual.replace("\r\n", "\n").encode("utf8")
    if "dwi-" + sha(raw) != key:
        raise ValueError("Source mismatch or truncated Wiki response")
    return parse_source(raw)


def excerpts(blocks, term=None, context=2):
    """Return matching blocks and immediate neighbours with their original numbers."""
    if not 0 <= context <= 10:
        raise ValueError("Context must be between 0 and 10")
    if not term:
        yield from enumerate(blocks, 1)
        return
    last = -1
    for index, block in enumerate(blocks):
        if term.casefold() not in dump(block).casefold():
            continue
        for j in range(max(last + 1, index - context), min(len(blocks), index + context + 1)):
            yield j + 1, blocks[j]
            last = j


def original(item, root, client):
    h = item["sha256"]
    if not re.fullmatch("[0-9a-f]{64}", h) or item["ext"] not in (".png", ".jpg"):
        raise ValueError("Invalid image metadata")
    if client:
        raw = client.download(item["assetId"])
    else:
        if item["assetId"] != "local-" + h:
            raise ValueError("Use --wiki to download Immich originals")
        raw = (root / "images" / (h + item["ext"])).read_bytes()
    if image_type(raw) != item["ext"] or sha(raw) != h:
        raise ValueError("Image checksum mismatch")
    return raw


def bundle(root, key, out, selected, remote=False):
    """Build an agent-neutral working folder. No document renderer required by the reader."""
    doc = check_wiki(key) if remote else load_index(root, key)
    blocks = doc["blocks"]
    if not selected or any(n < 1 or n > len(blocks) for n in selected):
        raise ValueError("Choose valid block numbers")
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    pack = {"schema": "dwi.bundle.v1", "source": doc["source"],
            "docSha256": doc["docSha256"], "index": key,
            "origin": "wiki" if remote else "local", "blocks": []}
    with tempfile.TemporaryDirectory(dir=out) as scratch:
        stage = Path(scratch)
        needs_images = any("sha256" in blocks[n-1] for n in selected)
        with session() if remote and needs_images else nullcontext() as client:
            for n in selected:
                item = dict(blocks[n-1], number=n)
                if "sha256" in item:
                    data = original(item, root, client)
                    item["file"] = "images/" + item["sha256"] + item["ext"]
                    safe_write(stage / item["file"], data)
                pack["blocks"].append(item)
        safe_write(stage / "bundle.json", json.dumps(pack, ensure_ascii=False, indent=2).encode())
        if (stage / "images").exists():
            (stage / "images").rename(out / "images")
        (stage / "bundle.json").rename(out / "bundle.json")
    print("Bundle OK", len(selected), "blocks")


def render(root, key, out, selected=None, remote=False, title=None):
    doc = check_wiki(key) if remote else load_index(root, key)
    blocks = doc["blocks"]
    ids = selected or list(range(1, len(blocks) + 1))
    if any(i < 1 or i > len(blocks) for i in ids):
        raise ValueError("Invalid block")
    if out.suffix.lower() != ".docx" or out.exists():
        raise ValueError("Supply a new .docx path")
    word = Document()
    page = word.sections[0]
    page.page_width, page.page_height = Cm(21), Cm(29.7)
    page.left_margin = page.right_margin = Cm(2.25)
    normal = word.styles["Normal"]
    normal.font.size = Pt(12)

    def paragraph(text, size=12, bold=False):
        p = word.add_paragraph()
        run = p.add_run(text)
        run.font.name = "Times New Roman"
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体" if bold else "宋体")
        run.bold = bold
        run.font.size = Pt(size)
        p.paragraph_format.keep_with_next = bold
        return p

    if title:
        paragraph(title, 18, True)
    hashes = set()
    with session() if remote else nullcontext() as client:
        for i in ids:
            item = blocks[i-1]
            if "text" in item:
                paragraph(item["text"])
            elif "heading" in item:
                paragraph(item["heading"], 15 if item["level"] == 1 else 13, True)
            elif "rows" in item:
                rows = item["rows"]
                table = word.add_table(rows=len(rows), cols=max(map(len, rows)))
                table.style = "Table Grid"
                for row, texts in zip(table.rows, rows):
                    for cell, text in zip(row.cells, texts):
                        cell.text = text
            else:
                raw = original(item, root, client)
                hashes.add(item["sha256"])
                shape = word.add_picture(io.BytesIO(raw), width=Cm(16))
                if shape.height > Cm(20):
                    shape.width = round(shape.width * Cm(20) / shape.height)
                    shape.height = Cm(20)
                word.paragraphs[-1].alignment = 1
    buf = io.BytesIO()
    word.save(buf)
    with zipfile.ZipFile(buf) as z:
        if {sha(z.read(f)) for f in z.namelist() if f.startswith("word/media/")} != hashes:
            raise ValueError("Embedded image mismatch")
    safe_write(out, buf.getvalue())
    print("DOCX OK", len(word.tables), "tables,", len(word.inline_shapes), "image references")


def verify_source(doc, source):
    """Rebuild the index from an approved DOCX, then verify each original once."""
    expected, pictures = extract(source)
    if expected["docSha256"] != doc["docSha256"]:
        raise ValueError("DOCX checksum mismatch. Check the approved version.")
    checks = {}
    for n, (local, remote) in enumerate(zip(expected["blocks"], doc["blocks"]), 1):
        if "sha256" in local:
            if not remote.get("assetId"):
                raise ValueError(f"Missing image ID at block {n}")
            local["assetId"] = remote["assetId"]
            checks.setdefault((local["sha256"], local["assetId"]), (n, local))
    if markdown(expected) != markdown(doc):
        raise ValueError("Source name, content or image position differs from the index")
    print("Source OK", len(expected["blocks"]), "blocks,",
          sum("rows" in b for b in expected["blocks"]), "tables,", len(pictures), "unique images")
    if not checks:
        print("No images in source. Immich NOT checked.")
        return
    print("Checking Immich MCP and originals", flush=True)
    with session() as client:
        for i, (n, item) in enumerate(checks.values(), 1):
            print(f"Checking {i}/{len(checks)} - block {n}", flush=True)
            original(item, None, client)
    print("Immich OK -", len(checks), "image links verified against source")


def doctor(key=None, image=None, source=None):
    """Verify reader access without publishing, printing content or saving images."""
    if image is not None and (not key or image < 1):
        raise ValueError("Supply an index key and a positive image block number")
    if source is not None and (not key or image is not None):
        raise ValueError("Supply an index key and --source without --image")
    print("Checking Wiki API and project", flush=True)
    wiki = Wiki()
    print("Wiki OK")
    if not key:
        print("Visible DWI indexes:", len(wiki.source_keys()))
        print("Image NOT checked. Use doctor KEY --image BLOCK.")
        return
    doc = check_wiki(key, wiki)
    print("Index OK")
    if image is None and source is None:
        print("Image NOT checked. Use --image BLOCK.")
        return
    if os.getenv("MCP_MODE", "static") not in ("static", "gateway"):
        raise ValueError("Expected static or gateway for MCP_MODE")
    if source is not None:
        return verify_source(doc, source)
    if image > len(doc["blocks"]) or "assetId" not in doc["blocks"][image - 1]:
        raise ValueError("Choose an image block from inspect --wiki")
    print("Checking Immich MCP and original", flush=True)
    with session() as client:
        original(doc["blocks"][image - 1], None, client)
    print("Immich OK - original SHA-256 verified")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    p = sub.add_parser("import")
    p.add_argument("input", type=Path)
    p.add_argument("--upload", action="store_true")
    q = sub.add_parser("publish")
    q.add_argument("target", type=Path)
    r = sub.add_parser("report")
    r.add_argument("key")
    r.add_argument("output", type=Path)
    r.add_argument("--blocks", type=int, nargs="+")
    r.add_argument("--title")
    r.add_argument("--wiki", action="store_true")
    i = sub.add_parser("inspect")
    i.add_argument("key")
    i.add_argument("--wiki", action="store_true")
    i.add_argument("--find", help="Print only matching blocks and nearby context")
    i.add_argument("--context", type=int, default=2, help="Adjacent blocks per side, 0-10")
    b = sub.add_parser("bundle", help="Export selected evidence and images for any agent")
    b.add_argument("key")
    b.add_argument("output", type=Path)
    b.add_argument("--blocks", required=True, type=int, nargs="+")
    b.add_argument("--wiki", action="store_true")
    for cmd in (p, q, r, i, b):
        cmd.add_argument("--data", type=Path, default=Path("data"))
    sub.add_parser("search").add_argument("query")
    diag = sub.add_parser("doctor", help="Check Wiki and optionally one linked Immich image")
    diag.add_argument("key", nargs="?")
    scope = diag.add_mutually_exclusive_group()
    scope.add_argument("--image", type=int, help="Image block number from inspect")
    scope.add_argument("--source", type=Path, help="Verify approved DOCX and download all linked originals for comparison")
    catalog = sub.add_parser("catalog", help="List raw index keys or scan a bounded set by keyword")
    catalog.add_argument("keyword", nargs="?")
    catalog.add_argument("--limit", type=int, default=20)
    catalog.add_argument("--offset", type=int, default=0)
    sub.add_parser("rescan")
    a = cli.parse_args()
    if a.action == "doctor":
        doctor(a.key, a.image, a.source)
    elif a.action == "import":
        batch(a.input, a.data, a.upload)
    elif a.action == "publish":
        publish(a.data, a.target)
    elif a.action == "bundle":
        bundle(a.data, a.key, a.output, a.blocks, a.wiki)
    elif a.action == "report":
        render(a.data, a.key, a.output, a.blocks, a.wiki, a.title)
    elif a.action == "inspect":
        d = check_wiki(a.key) if a.wiki else load_index(a.data, a.key)
        for n, block in excerpts(d["blocks"], a.find, a.context):
            print(n, dump(block))
    elif a.action == "catalog":
        if not 1 <= a.limit <= 100 or a.offset < 0:
            raise ValueError("Expected limit 1..100 and non-negative offset")
        wiki = Wiki()
        keys = wiki.source_keys()
        for key in keys[a.offset:a.offset + a.limit]:
            if not a.keyword:
                print(key)
                continue
            doc = check_wiki(key, wiki)
            hits = [n for n, _ in excerpts(doc["blocks"], a.keyword, 0)]
            if hits or a.keyword.casefold() in doc["source"].casefold():
                print(key, dump(doc["source"]), "blocks", *hits)
        print("Listed keys:", len(keys), "next offset:",
              min(len(keys), a.offset + a.limit), file=sys.stderr)
    elif a.action == "search":
        for path in Wiki().search(a.query):
            print(path)
    else:
        Wiki().rescan()
        print("Rescan requested. Verify indexing separately.")


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except urllib.error.HTTPError as e:
        sys.exit("HTTP " + str(e.code) + " - check endpoint, project and permissions")
    except Exception as e:
        sys.exit(type(e).__name__ + (": " + str(e) if type(e) is ValueError else
                 " - check input, output path and service configuration"))
