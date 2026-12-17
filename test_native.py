import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile
from docx import Document
from agent_wiki import digest, ingest, load, invoke, media, publish, keys, original
from aw_client import Client
from demo import fixture


class Native(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name)
        self.f = self.p / "sample.docx"
        fixture(self.f)
        self.key = ingest(self.p, self.f)
        self.doc = load(self.p, self.key)
        self.image = self.doc["blocks"][3]

    def test_import_twice(self):
        self.assertEqual(ingest(self.p, self.f), self.key)
        self.assertEqual(keys(self.p), [self.key])
        self.assertEqual(len(list((self.p/"wiki/media/agent-wiki").glob("*"))), 1)
        self.assertEqual(self.image["sha256"], self.doc["blocks"][-1]["sha256"])
        self.assertNotEqual(self.image["section"], self.doc["blocks"][-1]["section"])

    def test_tampering(self):
        (self.p/media(self.image)).write_bytes(b"bad")
        with self.assertRaises(ValueError):
            invoke(self.p,"get_image",dict(key=self.key,number=4))
        (self.p/"raw/sources"/(self.key+".md")).write_bytes(b"edited")
        with self.assertRaises(ValueError):
            load(self.p,self.key)

    def test_publish_and_check(self):
        root = self.p / "other"
        root.mkdir()
        key = publish(root, self.doc, {self.image["sha256"]: original(self.p, self.image)})
        self.assertEqual(load(root, key), self.doc)
        self.assertEqual(original(root, self.image), original(self.p, self.image))

    def test_reject_untrusted_args(self):
        for key, number in [("../x",4),(self.key,-1),(self.key,True),(self.key,2)]:
            with self.assertRaises(ValueError):
                invoke(self.p,"get_image",dict(key=key,number=number))
        with self.assertRaises(ValueError):
            invoke(self.p,"get_image",dict(key=self.key,number=4,path="/etc/passwd"))

    def test_stdio(self):
        with subprocess.Popen([sys.executable,"-I",str(Path(__file__).with_name("agent_wiki.py")),
                               "--project",str(self.p),"serve"], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE) as proc:
            try:
                c = Client(proc.stdout,proc.stdin)
                self.assertEqual(len(c.rpc("tools/list", {})["tools"]),5)
                self.assertTrue(c.call("search_knowledge",query="采样")["hits"])
                self.assertEqual(c.call("search_images",query="主机监控")["hits"][0]["number"],4)
                self.assertEqual(c.call("get_context",key=self.key,number=4,radius=1)["blocks"][0]["rows"][0][0],"对象")
                self.assertTrue(c.rpc("tools/call",dict(name="get_image",arguments={"key":"bad","number":4}))["isError"])
                p=self.p/"out"
                c.export(self.key,[1,2,3,4],p)
                self.assertEqual(len(Document(p/"report.docx").tables),1)
                with ZipFile(p/"report.docx") as z:
                    self.assertEqual(digest(z.read("word/media/image1.png")),self.image["sha256"])
            finally:
                proc.stdin.close()
                proc.wait(timeout=10)
