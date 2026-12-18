"""Reference MCP stdio reader. Keep binary images out of model text."""
import argparse
import base64
import json
from pathlib import Path
import subprocess
import tempfile

from agent_wiki import encode, digest, media, require, put


class Client:
    def __init__(self, reader, writer):
        self.reader, self.writer, self.seq = reader, writer, 0
        self.rpc("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                                   clientInfo=dict(name="aw-reader", version="1")))
        self.writer.write(encode(dict(jsonrpc="2.0", method="notifications/initialized")) + b"\n")
        self.writer.flush()

    def rpc(self, method, params):
        self.seq += 1
        self.writer.write(encode(dict(jsonrpc="2.0", method=method, params=params, id=self.seq)) + b"\n")
        self.writer.flush()
        raw = self.reader.readline(25*1024*1024)
        require(raw.endswith(b"\n"))
        msg = json.loads(raw)
        require(msg.get("id") == self.seq and "result" in msg)
        return msg["result"]

    def call(self, name, **args):
        result = self.rpc("tools/call", dict(name=name, arguments=args))
        require(not result.get("isError"))
        parts = result["content"]
        meta = json.loads(parts[0]["text"])
        if name == "get_image":
            require(parts[1]["type"] == "image" and meta["key"] == args["key"])
            raw = base64.b64decode(parts[1]["data"], validate=True)
            require(meta["block"]["number"] == args["number"] and digest(raw) == meta["block"]["sha256"])
            return raw
        return meta

    def export(self, key, numbers, out):
        from docx import Document
        from docx.shared import Cm
        require(not out.exists())
        data = self.call("get_materials", key=key, numbers=numbers)
        require(data["key"] == key and [b["number"] for b in data["blocks"]] == numbers)
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            stage = Path(tmp) / "result"
            stage.mkdir()
            report = Document()
            for b in data["blocks"]:
                if "sha256" in b:
                    raw = self.call("get_image", key=key, number=b["number"])
                    require(digest(raw) == b["sha256"])
                    require(b["ext"] in (".png",".jpg",".gif",".webp"))
                    b["file"] = "images/" + b["sha256"] + b["ext"]
                    put(stage, b["file"], raw)
                    if b["ext"]==".webp":
                        from PIL import Image
                        import io
                        png=io.BytesIO()
                        with Image.open(io.BytesIO(raw)) as im:
                            im.save(png,"PNG")
                        report.add_picture(png,width=Cm(15))
                    else:
                        report.add_picture(str(stage / b["file"]), width=Cm(15))
                elif "rows" in b:
                    t = report.add_table(rows=len(b["rows"]), cols=max(map(len, b["rows"])))
                    t.style = "Table Grid"
                    for i,row in enumerate(b["rows"]):
                        for j,value in enumerate(row):
                            t.cell(i,j).text = value
                elif "heading" in b:
                    report.add_heading(b["heading"], min(9, b["level"]))
                else:
                    report.add_paragraph(b["text"])
            report.save(str(stage/"report.docx"))
            put(stage, "bundle.json", encode(data))
            stage.rename(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--search")
    ap.add_argument("--images", action="store_true")
    ap.add_argument("--key")
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--number", type=int)
    ap.add_argument("--blocks", type=int, nargs="+")
    ap.add_argument("--out", type=Path)
    ap.add_argument("server", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    require(a.server[:1] == ["--"] and len(a.server) > 1)
    with subprocess.Popen(a.server[1:], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        try:
            c = Client(proc.stdout, proc.stdin)
            if a.search:
                args = {"query":a.search, "offset":a.offset}
                if a.key:
                    args["key"] = a.key
                result = c.call("search_images" if a.images else "search_knowledge", **args)
            elif a.number:
                result = c.call("get_context", key=a.key, number=a.number)
            elif a.blocks and a.out:
                c.export(a.key, a.blocks, a.out)
                result = {"exported": len(a.blocks)}
            else:
                result = c.rpc("tools/list", {})
            print(json.dumps(result, ensure_ascii=False, indent=2))
        finally:
            proc.stdin.close()
            if proc.wait(timeout=10):
                raise RuntimeError("Server failed")


if __name__ == "__main__":
    main()
