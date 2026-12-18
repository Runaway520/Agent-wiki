"""Synthetic Markdown fixture. Does not impersonate ingestion by the desktop app."""
import json
from pathlib import Path
import tempfile
import threading

from waitress import create_server
from reader import Remote
from test_pages import fixture
from suite import WikiLibrary,create
from zipfile import ZipFile


def demo():
    Path("demo").mkdir(exist_ok=True)
    root=Path(tempfile.mkdtemp(prefix="wiki-",dir="demo")).resolve()
    page=fixture(root/"project")
    lib=WikiLibrary(root/"project",root/"private")
    lib.scan()
    key,=lib.active(False)
    name="demo"
    server=create_server(create(lib,"http://127.0.0.1"),host="127.0.0.1",port=0)
    threading.Thread(target=server.run,daemon=True).start()
    try:
        cli=Remote("http://127.0.0.1:"+str(server.effective_port)+"/mcp",lib.issue(name,"reader"))
        assert not cli.call("search_images",query="监控")["hits"]
        lib.release(key,True)
        assert cli.call("search_knowledge",query="采样次数")["hits"][0]["kind"]=="table"
        assert cli.call("search_images",query="主机监控")["hits"][0]["number"]==4
        cli.export(key,[1,2,3,4],root/"materials")
        with ZipFile(root/"materials/report.docx") as z:
            assert z.read("word/media/image1.png")== (root/"project/wiki/media/monitor/chart.png").read_bytes()
        lib.release(key,False)
        assert not cli.call("search_knowledge",query="采样次数")["hits"]
        try:
            cli.call("get_image",key=key,number=4)
        except ValueError:
            pass
        else:
            raise RuntimeError("Withdrawal failed")
        print("Synthetic Markdown",page)
        print("DOCX OK",root/"materials/report.docx")
        print("Withdrawal OK")
    finally:
        with lib.db() as d:
            d.execute("DELETE FROM users")
        server.close()


if __name__=="__main__":
    demo()
