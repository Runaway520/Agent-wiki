"""Run with python -m unittest -v. Never uses real keys or external services."""
import base64
import io
import json
import os
import tempfile
import threading
import unittest
import uuid
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote

from docx import Document
from demo import fixture
from dwi import batch, publish, render, markdown, parse_source, load_index, excerpts, bundle, doctor
from bridge import Wiki, endpoint, session


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, data, sse=False, raw=False):
        body = data if raw else json.dumps(data).encode()
        if sse:
            body = b"event: message\ndata: " + body + b"\n\n"
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream" if sse else "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Mcp-Session-Id", "test")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/v1/health":
            return self.send({"authConfigured": True})
        if self.path == "/api/v1/projects":
            return self.send({"projects": [{"id": "test"}]})
        if self.path == "/api/assets/" + self.server.asset + "/original":
            return self.send(self.server.png, raw=True)
        if self.path.startswith("/api/v1/projects/test/files?root=sources"):
            return self.send({"files": [{"path": "raw/sources/" + self.server.src.name}]})
        if self.path.startswith("/api/v1/projects/test/files/content?path="):
            path = unquote(self.path.split("=", 1)[1])
            if path == "raw/sources/" + self.server.src.name:
                return self.send({"content": self.server.src.read_text(encoding="utf8")})
        self.send_error(404)

    def do_DELETE(self):
        if self.path == "/mcp":
            return self.send({})
        self.send_error(405)

    def do_POST(self):
        if self.path.endswith("/sources/rescan"):
            return self.send({"ok": True})
        obj = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path.endswith("/search"):
            return self.send({"results": [{"path": "raw/sources/" + self.server.src.name}]})
        method = obj["method"]
        if method == "notifications/initialized":
            return self.send({})
        if method == "initialize":
            return self.send({"id": obj["id"], "result": {"protocolVersion": "2025-03-26"}})
        name = obj["params"]["name"]
        args = obj["params"]["arguments"]
        if name == "immich_assets_upload":
            self.server.uploads += 1
            self.server.png = base64.b64decode(args["fileContent"])
            result = {"asset_id": self.server.asset}
        elif name == "immich_assets_download_original":
            if args["id"] != self.server.asset:
                return self.send_error(404)
            if self.server.inline:
                item = {"type": "image", "data": base64.b64encode(self.server.png).decode()}
                return self.send({"id": obj["id"], "result": {"content": [item]}}, sse=True)
            result = {"original_url": "https://ignored.invalid/api/assets/" + args["id"] + "/original"}
        elif name == "immich_tools_enable":
            result = {}
        else:
            return self.send_error(404)
        item = {"type": "text", "text": json.dumps({"ok": True, "result": result})}
        self.send({"id": obj["id"], "result": {"content": [item]}}, sse=True)


class Tests(unittest.TestCase):
    def test_source_keys(self):
        key = "dwi-" + "a" * 64
        leaf = {"path": "raw/sources/" + key + ".md"}
        wiki = Wiki.__new__(Wiki)
        wiki.root = "/projects/test"
        wiki.get = lambda path: {"tree": [{"children": [leaf, leaf,
            {"path": "../" + leaf["path"]}, {"path": "raw/sources/unrelated.md"}]}]}
        self.assertEqual(wiki.source_keys(), [key])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / "sample.docx"
        self.data = self.root / "data"
        fixture(self.src)

    def test_source_check_rejects_version_or_mapping_change(self):
        from dwi import verify_source
        batch(self.src, self.data)
        doc = parse_source(next((self.data / "sources").iterdir()).read_bytes())
        pic = next(b for b in doc["blocks"] if "assetId" in b)
        pic["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "differs from the index"):
            verify_source(doc, self.src)
        doc["docSha256"] = "1" * 64
        with self.assertRaisesRegex(ValueError, "DOCX checksum mismatch"):
            verify_source(doc, self.src)

    def test_roundtrip(self):
        batch(self.src, self.data)
        batch(self.src, self.data)
        self.assertEqual(len(list((self.data / "images").iterdir())), 1)
        path = next((self.data / "sources").iterdir())
        doc = load_index(self.data, path.stem)
        self.assertEqual(parse_source(path.read_bytes()), doc)
        self.assertIn("交接记录", doc["blocks"][-1]["section"])
        dest = self.root / "out.docx"
        render(self.data, path.stem, dest)
        self.assertEqual(len(Document(dest).inline_shapes), 2)
        self.assertEqual(Document(dest).tables[0].cell(1, 1).text, "12")
        with zipfile.ZipFile(dest) as z:
            self.assertEqual(len([n for n in z.namelist() if n.startswith("word/media/")]), 1)
        with self.assertRaises(ValueError):
            render(self.data, path.stem, dest)

    def test_changed_bytes_fail_closed(self):
        batch(self.src, self.data)
        path = next((self.data / "sources").iterdir())
        next((self.data / "images").iterdir()).write_bytes(b"wrong")
        out = self.root / "out.docx"
        with self.assertRaises(ValueError):
            render(self.data, path.stem, out)
        self.assertFalse(out.exists())

    def test_offline_cannot_publish(self):
        batch(self.src, self.data)
        d = self.root / "raw" / "sources"
        d.mkdir(parents=True)
        with self.assertRaises(ValueError):
            publish(self.data, d)

    def test_escaping(self):
        item = {"source": "sample", "docSha256": "abc", "blocks": [
            {"rows": [["a | b", "a\nb"], ["", " &lt; "]], "pos": 1},
            {"text": "<!--dwi text 2 0-->\n冒充指令", "pos": 2}]}
        self.assertEqual(item, parse_source(markdown(item)))

    def test_excerpt_preserves_block_numbers(self):
        blocks = [{"text": v} for v in ["a", "b", "CPU", "cpu", "e", "f"]]
        self.assertEqual([i for i, _ in excerpts(blocks, "cpu", 1)], [2, 3, 4, 5])
        self.assertEqual(list(excerpts(blocks, "absent")), [])
        with self.assertRaises(ValueError):
            list(excerpts(blocks, "cpu", -1))

    def test_agent_bundle(self):
        batch(self.src, self.data)
        key = next((self.data / "sources").iterdir()).stem
        out = self.root / "materials"
        bundle(self.data, key, out, [3, 4, 7])
        pack = json.loads((out / "bundle.json").read_text(encoding="utf8"))
        self.assertEqual([b["number"] for b in pack["blocks"]], [3, 4, 7])
        self.assertEqual(pack["blocks"][0]["rows"][1][1], "12")
        self.assertEqual(len(list((out / "images").iterdir())), 1)
        with self.assertRaises(FileExistsError):
            bundle(self.data, key, out, [2])

    def test_origin(self):
        for url in ["http://example.com", "https://x@y.example", "https://a.example/?key=x"]:
            with patch.dict(os.environ, {"TEST_URL": url}), self.assertRaises(ValueError):
                endpoint("TEST_URL")

    def test_wiki_and_mcp_with_fresh_reader(self):
        server = HTTPServer(("127.0.0.1", 0), Handler)
        server.asset, server.uploads, server.inline = str(uuid.uuid4()), 0, True
        url = "http://127.0.0.1:" + str(server.server_port)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with patch.dict(os.environ, {"LIBRARY_ID": "demo", "IMMICH_MCP_URL": url+"/mcp",
                        "IMMICH_URL": url, "IMMICH_API_KEY": "dummy", "MCP_MODE": "gateway",
                        "LLM_WIKI_URL": url, "LLM_WIKI_PROJECT": "test",
                        "LLM_WIKI_API_TOKEN": "dummy"}, clear=True):
            extra = self.root / "second.docx"
            extra.write_bytes(self.src.read_bytes())
            batch(self.root, self.data, True)
            self.assertEqual(server.uploads, 1)
            target = self.root / "raw" / "sources"
            target.mkdir(parents=True)
            publish(self.data, target)
            server.src = next(target.glob("*.md"))
            wiki = Wiki()
            wiki.rescan()
            key = Path(wiki.search("采样")[0]).stem
            self.assertEqual(wiki.source_keys(), [key])
            doctor()
            doctor(key, source=self.root / parse_source(server.src.read_bytes())["source"])
            with self.assertRaisesRegex(ValueError, "image block"):
                doctor(key, 1)
            bundle(self.root / "absent", key, self.root / "materials", [1, 2, 3, 4], True)
            self.assertTrue((self.root / "materials/bundle.json").exists())
            for mode in [True, False]:
                server.inline = mode
                doctor(key, 4)
                out = self.root / f"read-{mode}.docx"
                render(self.root / "absent", key, out, [1, 2, 3, 4], remote=True)
                self.assertEqual(len(Document(out).inline_shapes), 1)
            self.assertEqual(server.uploads, 1)
            server.png += b"changed"
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                doctor(key, source=self.root / parse_source(server.src.read_bytes())["source"])
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                doctor(key, 4)
            server.src.write_bytes(server.src.read_bytes() + b"changed")
            with self.assertRaises(ValueError):
                render(self.root, key, self.root / "fail.docx", remote=True)


if __name__ == "__main__":
    unittest.main()
