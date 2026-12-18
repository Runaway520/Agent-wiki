import tempfile
from pathlib import Path
import unittest

import agent_wiki as aw
from wiki_pages import WikiLibrary, link
from demo import sample_chart


def fixture(root):
    p=root/"wiki/sources/monitor.md"
    for d in [p.parent,root/"wiki/media/monitor",root/"raw/sources"]:
        d.mkdir(parents=True,exist_ok=True)
    (root/"wiki/media/monitor/chart.png").write_bytes(sample_chart())
    p.write_text("---\ntitle: 测试\n---\n# 主机监控\n本组为合成演示数据，共十二次采样。\n"
                 "|对象|采样次数|\n|---|---|\n|示例主机|12|\n"
                 "![主机监控采样分布](../media/monitor/chart.png)\n",encoding="utf-8")
    return p


class Pages(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir=Path(tmp.name)
        self.root=self.dir/"project"
        self.page=fixture(self.root)
        self.pic=self.root/"wiki/media/monitor/chart.png"
        self.lib=WikiLibrary(self.root,self.dir/"state")
        self.lib.scan()
        self.key,=self.lib.active(False)

    def test_read_native_no_derivatives(self):
        self.assertFalse(self.lib.active())
        self.lib.release(self.key,True)
        doc=self.lib.load_page(self.key)
        self.assertEqual(doc["blocks"][2]["rows"][1],["示例主机","12"])
        self.assertEqual(doc["blocks"][3]["pos"],9)
        self.assertEqual(self.lib.original(doc["blocks"][3]),sample_chart())
        self.assertFalse(list((self.root/"raw/sources").iterdir()))
        self.assertFalse((self.root/".agent-wiki").exists())

    def test_change_and_delete(self):
        self.lib.release(self.key,True)
        self.page.write_text("# 换版",encoding="utf8")
        self.assertFalse(self.lib.active())
        self.lib.scan()
        self.assertFalse(self.lib.active())
        key,=self.lib.active(False)
        self.assertNotEqual(self.key,key)
        self.lib.release(key,True)
        self.page.unlink()
        self.assertFalse(self.lib.active())

    def test_media_substitution(self):
        self.lib.release(self.key,True)
        self.pic.write_bytes(sample_chart()+b"v2")
        self.assertFalse(self.lib.active())
        self.lib.scan()
        self.assertFalse(self.lib.active())
        with self.assertRaises(ValueError):
            self.lib.load_page(self.key)

    def test_native_gallery(self):
        self.page.write_text("# 页面\n<!-- llm-wiki:embedded-images -->\n## 图集\n"
            "![采样图](media/monitor/chart.png)\n<!-- llm-wiki:embedded-images -->",encoding="utf8")
        self.lib.scan()
        key,=self.lib.active(False)
        self.assertTrue(self.lib.load_page(key,False)["blocks"][-1]["gallery"])

    def test_outside_and_literal(self):
        self.page.write_text("# 页面\n![图](../../private/a.png)",encoding="utf8")
        self.lib.scan()
        self.assertFalse(self.lib.active(False))
        self.assertTrue(self.lib.failures)
        self.page.write_text("# 页面\n~~~\n![图](../media/monitor/chart.png)\n~~~\n![外部](https://example.org/logo.png)",encoding="utf8")
        self.lib.scan()
        row,=self.lib.active(False).values()
        self.assertEqual(row["images"],0)

    def test_editor_checks_page_version(self):
        self.page.write_text("# 标题\n正文\n",encoding="utf8")
        args=(self.root,"wiki/sources/monitor.md","wiki/media/monitor/chart.png",2,"采样图")
        with self.assertRaises(ValueError):
            link(*args,"bad")
        link(*args,aw.digest(self.page.read_bytes()))
        self.assertIn("![采样图](../media/monitor/chart.png)",self.page.read_text("utf8"))
        with self.assertRaises(ValueError):
            link(*args,aw.digest(self.page.read_bytes()))
