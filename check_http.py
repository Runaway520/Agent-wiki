"""Run with an isolated SDK installation. Starts a disposable localhost service."""
import asyncio
import base64
import json
from pathlib import Path
import tempfile
from threading import Thread

from demo import fixture,sample_chart
from suite import Library,create


async def check(base,admin,reader,src):
    import httpx
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client
    async with httpx.AsyncClient(headers={"Authorization":"Bearer "+reader},trust_env=False) as client:
        async with streamable_http_client(base+"/mcp",http_client=client) as (rd,wr,_):
            async with ClientSession(rd,wr) as session:
                init = await session.initialize()
                tools = await session.list_tools()
                assert len(tools.tools)==5
                print("MCP",init.protocolVersion,"tools",len(tools.tools))
                async with httpx.AsyncClient(headers={"Authorization":"Bearer "+admin},trust_env=False) as ui:
                    r = await ui.post(base+"/api/upload",content=src.read_bytes(),headers={"X-Filename":"sample.docx"})
                    key = r.raise_for_status().json()["key"]
                    route = base+"/api/release/"+key
                    async def search():
                        hits = await session.call_tool("search_images",arguments={"query":"监控"})
                        return json.loads(hits.content[0].text)["hits"]
                    assert not await search()
                    (await ui.post(route,json={"live":True})).raise_for_status()
                    pos = (await search())[0]["number"]
                    args = {"key":key,"number":pos}
                    img = await session.call_tool("get_image",arguments=args)
                    assert base64.b64decode(img.content[1].data)==sample_chart()
                    (await ui.post(route,json={"live":False})).raise_for_status()
                    assert (await session.call_tool("get_image",arguments=args)).isError
                    print("PASS pending / publish / original bytes / withdrawal")


if __name__=="__main__":
    from waitress import create_server
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root/"project/raw/sources").mkdir(parents=True)
        lib = Library(root/"project",root/"state")
        fixture(root/"sample.docx")
        srv = create_server(create(lib,"http://127.0.0.1"),host="127.0.0.1",port=0)
        Thread(target=srv.run,daemon=True).start()
        try:
            asyncio.run(check("http://127.0.0.1:"+str(srv.effective_port),lib.issue("a","admin"),
                              lib.issue("r","reader"),root/"sample.docx"))
        finally:
            srv.close()
