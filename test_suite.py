"""Synthetic integration tests. No business data or external model calls."""
import base64
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from demo import fixture, sample_chart
try:
    import flask
except ImportError:
    flask = None


@unittest.skipUnless(flask, "install requirements-server.txt for the web suite")
class Service(unittest.TestCase):
    def setUp(self):
        from suite import Library, create
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.base = Path(t.name)
        self.project = self.base/"project"
        self.raw = self.project/"raw"/"sources"
        self.raw.mkdir(parents=True)
        self.lib = Library(self.project,self.base/"state")
        self.c = create(self.lib,"https://wiki.example.org").test_client()
        self.admin = {"Authorization":"Bearer "+self.lib.issue("manager","admin")}
        self.reader = {"Authorization":"Bearer "+self.lib.issue("eva","reader")}
        self.file = self.base/"sample.docx"
        fixture(self.file)

    def upload(self):
        return self.c.post("/api/upload",headers=dict(self.admin,**{"X-Filename":"sample.docx"}),
                           data=self.file.read_bytes()).get_json()["key"]

    def call(self, name, **kwargs):
        r = self.c.post("/mcp",headers=self.reader,json=dict(jsonrpc="2.0",id=42,
            method="tools/call",params=dict(name=name,arguments=kwargs)))
        return r.get_json()["result"]

    def hits(self,name,query):
        return json.loads(self.call(name,query=query)["content"][0]["text"])["hits"]

    def test_approval_bytes_and_revoke(self):
        key = self.upload()
        self.assertEqual(self.upload(),key)
        self.assertFalse(self.hits("search_images","监控"))
        self.assertTrue(self.call("get_image",key=key,number=4)["isError"])
        self.assertEqual(self.c.post("/api/release/"+key,json=dict(live=True),headers=self.admin).status_code,200)
        self.assertEqual(self.hits("search_knowledge","采样次数")[0]["kind"],"table")
        i = self.hits("search_images","监控")[0]
        self.assertEqual(base64.b64decode(self.call("get_image",key=key,number=i["number"])["content"][1]["data"]),sample_chart())
        self.assertEqual(self.c.get("/api/image/"+key+"/4",headers=self.admin).data,sample_chart())
        self.assertEqual(len(list((self.project/"wiki/media/agent-wiki").glob("*"))),1)
        self.lib.release(key,False)
        self.assertTrue(self.call("get_materials",key=key,numbers=[1,4])["isError"])
        self.assertFalse(self.hits("search_knowledge","采样次数"))

    def test_auth_and_origin(self):
        self.assertEqual(self.c.get("/api/docs").status_code,401)
        self.assertEqual(self.c.get("/api/docs",headers=self.reader).status_code,403)
        self.assertEqual(self.c.post("/mcp",headers=self.admin).status_code,403)
        self.assertEqual(self.c.get("/mcp",headers=self.reader).status_code,405)
        self.assertEqual(self.c.post("/mcp",headers=dict(self.reader,Origin="https://other.example.org")).status_code,403)
        self.assertEqual(self.c.post("/api/upload",headers=dict(self.admin,**{"X-Filename":"..%2Fsample.docx"})).status_code,400)
        with self.lib.db() as d:
            d.execute("DELETE FROM users WHERE name='eva'")
        self.assertEqual(self.c.post("/mcp",headers=self.reader).status_code,401)

    def test_watcher(self):
        f = self.raw/"sample.docx"
        f.write_bytes(self.file.read_bytes())
        self.lib.scan()
        self.assertFalse(self.lib.active(False))
        self.lib.scan()
        self.assertFalse(self.lib.active())
        key, = self.lib.active(False)
        self.lib.release(key,True)
        self.assertTrue(self.hits("search_knowledge","主机"))
        f.write_bytes(b"invalid")
        self.assertFalse(self.lib.active())
        self.lib.scan()
        self.lib.scan()
        self.assertTrue(self.lib.failures)
        self.assertTrue(self.call("get_image",key=key,number=4)["isError"])

    def test_caption_cache_and_semantic(self):
        from library import Vision
        with patch.dict(os.environ,AW_MODEL_URL="http://127.0.0.1:9000/v1",AW_VISION_MODEL="test",AW_EMBED_MODEL="tiny"):
            self.lib.vision = Vision()
        events = []
        def fake(path, data):
            events.append(path)
            if path == "/chat/completions":
                return dict(choices=[dict(message=dict(content="柱状图"))])
            return dict(data=[dict(embedding=[1,0])])
        self.lib.vision.call = fake
        key = self.upload()
        self.lib.enrich()
        self.assertFalse(events)
        self.lib.release(key,True)
        self.lib.enrich()
        self.lib.enrich()
        self.assertEqual(events.count("/chat/completions"),1)
        self.assertEqual(len(self.hits("search_visual","哪张图展示了趋势")),2)
        self.lib.release(key,False)
        self.assertFalse(self.hits("search_visual","趋势"))
