"""Agent-Wiki: project-scoped, read-only stdio MCP. No network listener."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

MAX = 16 * 1024 * 1024
KEY = re.compile(r"aw-[0-9a-f]{64}")
HEX = re.compile(r"[0-9a-f]{64}")


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(ok):
    if not ok:
        raise ValueError("invalid input or inconsistent project data")


def location(project, relative):
    root = project.resolve(strict=True)
    p = root
    for name in Path(relative).parts:
        require(name not in ("..", ".", "/", "\\"))
        p = p / name
        require(not p.is_symlink())
    require(p.resolve().is_relative_to(root))
    return p


def read(project, name):
    p = location(project, name)
    require(p.is_file() and p.stat().st_size <= MAX)
    return p.read_bytes()


def put(project, name, data):
    require(len(data) <= MAX)
    p = location(project, name)
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
        f.write(data)
    try:
        try:
            os.link(f.name, p)
        except FileExistsError:
            require(read(project, name) == data)
    finally:
        Path(f.name).unlink()


def media(b):
    require(HEX.fullmatch(b["sha256"]) and b["ext"] in (".png", ".jpg"))
    return "wiki/media/agent-wiki/" + b["sha256"] + b["ext"]


def markdown(doc):
    # Markdown for Wiki, immutable sidecar for exact table cells and DOCX positions.
    lines = ["# " + doc["source"].replace("\n", " "), "DOCX SHA256 " + doc["docSha256"]]
    for n, b in enumerate(doc["blocks"], 1):
        lines.append("<!-- aw block %d -->" % n)
        if "sha256" in b:
            lines.append(f"![figure {n}](../../{media(b)})")
        elif "rows" in b:
            for j, row in enumerate(b["rows"]):
                lines.append("| " + " | ".join(c.replace("|", "&#124;").replace("\n", "<br>") for c in row) + " |")
                if j == 0:
                    lines.append("|" + "---|" * len(row))
        elif "heading" in b:
            lines.append("#" * min(6, b["level"] + 1) + " " + b["heading"])
        else:
            lines.append(b["text"])
    return ("\n\n".join(lines) + "\n").encode()


def publish(project, doc, images):
    raw = encode(doc)
    key = "aw-" + digest(raw)
    md = markdown(doc)
    for b in doc["blocks"]:
        if "sha256" in b:
            name = media(b)
            data = images[b["sha256"]]
            require(digest(data) == b["sha256"])
            put(project, name, data)
    put(project, ".agent-wiki/" + key + ".json", raw)
    put(project, "raw/sources/" + key + ".md", md)
    return key


def ingest(project, source):
    from docx_source import extract
    doc, images = extract(source)
    return publish(project, doc, images)


def load(project, key):
    require(isinstance(key, str) and KEY.fullmatch(key))
    raw = read(project, ".agent-wiki/" + key + ".json")
    require("aw-" + digest(raw) == key)
    doc = json.loads(raw)
    require(read(project, "raw/sources/" + key + ".md") == markdown(doc))
    return doc


def keys(project):
    source = location(project, "raw/sources")
    require(source.is_dir())
    return sorted(p.stem for p in source.glob("aw-*.md") if KEY.fullmatch(p.stem))


def original(project, b):
    require("sha256" in b)
    data = read(project, media(b))
    require(digest(data) == b["sha256"])
    return data


def contexts(doc):
    heads = {}
    for n, b in enumerate(doc["blocks"], 1):
        if "heading" in b:
            level = b["level"]
            heads = {k: v for k, v in heads.items() if k < level}
            heads[level] = b["heading"]
        yield dict(b, number=n, section=" / ".join(heads.values()))


def find(doc, query, images=False):
    blocks = list(contexts(doc))
    for i, b in enumerate(blocks):
        if images != ("sha256" in b):
            continue
        caption = b.get("text") or b.get("heading") or str(b.get("rows", ""))
        if images:
            near = blocks[max(0, i-2):i+3]
            caption = " ".join(x.get("text", "") for x in near if x["section"] == b["section"])
        haystack = caption + " " + (b["section"] if images else "")
        if query.casefold() in haystack.casefold():
            start = max(0, haystack.casefold().index(query.casefold()) - 64)
            yield dict(number=i+1, section=b["section"], excerpt=haystack[start:start+220],
                       kind="image" if images else "table" if "rows" in b else "text")


def pick(doc, numbers):
    require(isinstance(numbers, list) and 1 <= len(numbers) <= 64)
    require(all(type(n) is int and 1 <= n <= len(doc["blocks"]) for n in numbers))
    require(numbers == sorted(set(numbers)))
    return [b for b in contexts(doc) if b["number"] in numbers]


def response(data):
    raw = encode(data)
    require(len(raw) <= 1024 * 1024)
    return {"content": [{"type": "text", "text": raw.decode()}]}


D = {"type": "string", "pattern": "^aw-[0-9a-f]{64}$"}
N = {"type": "integer", "minimum": 1}
Q = {"type": "string", "minLength": 1, "maxLength": 200}
O = {"type": "integer", "minimum": 0}
SPECS = {
    "search_knowledge": ("Search headings, paragraphs and table cells by literal keyword. Optional key and offset.", {"query": Q, "key": D, "offset": O}, ["query"]),
    "search_images": ("Find image candidates by section and nearby text, not visual similarity. Inspect context before use.", {"query": Q, "key": D, "offset": O}, ["query"]),
    "get_context": ("Read source blocks around a 1-based block number, including section and table cells.", {"key": D, "number": N, "radius": dict(O, maximum=10)}, ["key", "number"]),
    "get_materials": ("Select up to 64 ordered block numbers. Images are references; call get_image for originals.", {"key": D, "numbers": {"type": "array", "items": N, "maxItems": 64, "minItems": 1, "uniqueItems": True}}, ["key","numbers"]),
    "get_image": ("Return the SHA-256 verified original PNG/JPEG for a selected image block.", {"key": D, "number": N}, ["key","number"]),
}


def invoke(project, name, args):
    _, props, required = SPECS[name]
    require(isinstance(args, dict) and set(required) <= args.keys() <= props.keys())
    key = args.get("key")
    if "key" in args:
        require(isinstance(key, str) and KEY.fullmatch(key))
    if name.startswith("search_"):
        query = args["query"]
        offset = args.get("offset", 0)
        require(isinstance(query, str) and 0 < len(query.strip()) <= 200)
        require(type(offset) is int and offset >= 0)
        hits = []
        skip = offset
        for k in [key] if key else keys(project):
            doc = load(project, k)
            for hit in find(doc, query, name == "search_images"):
                if skip:
                    skip -= 1
                    continue
                if len(hits) == 20:
                    return response(dict(hits=hits, nextOffset=offset+20))
                hits.append(dict(hit, key=k, source=doc["source"]))
        return response(dict(hits=hits, nextOffset=None))
    doc = load(project, key)
    meta = dict(key=key, source=doc["source"], docSha256=doc["docSha256"])
    if name == "get_materials":
        return response(dict(meta, blocks=pick(doc, args["numbers"])))
    n = args["number"]
    b = pick(doc, [n])[0]
    if name == "get_context":
        r = args.get("radius", 2)
        require(type(r) is int and 0 <= r <= 10)
        return response(dict(meta, blocks=[x for x in contexts(doc) if abs(x["number"]-n) <= r]))
    data = original(project, b)
    result = response(dict(meta, block=b))
    result["content"].append(dict(type="image", mimeType="image/png" if b["ext"] == ".png" else "image/jpeg",
                                  data=base64.b64encode(data).decode("ascii")))
    return result


def serve(project, stdin, stdout):
    ready = False
    for line in stdin:
        rid = None
        try:
            m = json.loads(line)
            require(isinstance(m, dict) and m.get("jsonrpc") == "2.0" and isinstance(m.get("method"), str))
            method = m["method"]
            if "id" not in m:
                continue
            rid = m["id"]
            params = m.get("params", {})
            if method == "initialize":
                v = params.get("protocolVersion")
                versions = ("2024-11-05","2025-03-26","2025-06-18","2025-11-25")
                result = dict(protocolVersion=v if v in versions else "2025-06-18",
                              capabilities={"tools": {"listChanged": False}},
                              serverInfo={"name": "agent-wiki", "version": "1.0.0"})
                ready = True
            elif method == "ping":
                result = {}
            elif not ready:
                raise ValueError()
            elif method == "tools/list":
                result = {"tools": [dict(name=name, description=desc, inputSchema=dict(
                    type="object", properties=props, required=req, additionalProperties=False),
                    annotations={"readOnlyHint": True}) for name,(desc,props,req) in SPECS.items()]}
            elif method == "tools/call":
                try:
                    result = invoke(project, params["name"], params["arguments"])
                except (OSError, ValueError, TypeError, KeyError, IndexError, RecursionError):
                    result = {"isError": True, "content": [{"type":"text","text":"Invalid arguments, missing file, size limit or integrity check failed."}]}
            else:
                raise LookupError()
            reply = {"result": result}
        except json.JSONDecodeError:
            reply = {"error": {"code": -32700, "message": "Parse error"}}
        except LookupError:
            reply = {"error": {"code": -32601, "message": "Method not found"}}
        except (TypeError, ValueError, AttributeError, RecursionError):
            reply = {"error": {"code": -32602, "message": "Invalid request"}}
        stdout.write(encode(dict(reply, jsonrpc="2.0", id=rid)) + b"\n")
        stdout.flush()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--project", required=True, type=Path)
    cmd = p.add_subparsers(dest="command", required=True)
    cmd.add_parser("serve")
    cmd.add_parser("verify")
    cmd.add_parser("import").add_argument("source", type=Path)
    cmd.add_parser("publish").add_argument("stage", type=Path)
    a = p.parse_args()
    root = a.project.resolve(strict=True)
    if a.command == "serve":
        serve(root, sys.stdin.buffer, sys.stdout.buffer)
    elif a.command == "import":
        files = [a.source] if a.source.is_file() else sorted(a.source.glob("*.docx"))
        require(files)
        for f in files:
            print(ingest(root, f))
    elif a.command == "publish":
        require(location(root,"raw/sources").is_dir())
        batch = keys(a.stage)
        require(batch)
        for key in batch:
            doc = load(a.stage, key)
            images = {b["sha256"]: original(a.stage, b) for b in doc["blocks"] if "sha256" in b}
            print(publish(root, doc, images))
    else:
        batch = keys(root)
        require(batch)
        for key in batch:
            doc = load(root, key)
            count = sum(bool(original(root, b)) for b in doc["blocks"] if "sha256" in b)
            print(key, len(doc["blocks"]), "blocks,", count, "verified images")


if __name__ == "__main__":
    main()
