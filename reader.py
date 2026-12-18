"""Employee CLI. Stateless HTTP MCP. Never put a token on the command line."""
import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import build_opener, Request

from agent_wiki import require, encode
from aw_client import Client
from library import NoRedirect


class Remote(Client):
    def __init__(self,url,token):
        u=urlsplit(url)
        require(u.hostname and not (u.username or u.password or u.query or u.fragment) and token)
        require(u.scheme=="https" or (u.scheme=="http" and u.hostname=="127.0.0.1"))
        self.opener=build_opener(NoRedirect())
        self.url=url
        self.headers={"Authorization":"Bearer "+token,"Content-Type":"application/json",
                      "Accept":"application/json, text/event-stream"}
        self.seq=0
        info=self.rpc("initialize",dict(protocolVersion="2025-11-25",capabilities={},
                      clientInfo=dict(name="agent-wiki-reader",version="3")))
        self.headers["MCP-Protocol-Version"]=info["protocolVersion"]
        self.rpc("notifications/initialized",{},True)

    def rpc(self,method,params,notify=False):
        msg=dict(jsonrpc="2.0",method=method,params=params)
        self.seq+=1
        if not notify:
            msg["id"]=self.seq
        with self.opener.open(Request(self.url,encode(msg),self.headers),timeout=120) as r:
            if notify:
                require(r.status==202)
                return
            data=json.loads(r.read(32*1024*1024))
            require(data["id"]==self.seq and "result" in data)
            return data["result"]


if __name__=="__main__":
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="action",required=True)
    sub.add_parser("search").add_argument("query")
    c=sub.add_parser("context")
    c.add_argument("key")
    c.add_argument("number",type=int)
    e=sub.add_parser("export")
    e.add_argument("key")
    e.add_argument("out",type=Path)
    e.add_argument("numbers",type=int,nargs="+")
    a=p.parse_args()
    client=Remote(os.environ["AGENT_WIKI_URL"],os.environ["AGENT_WIKI_TOKEN"])
    if a.action=="export":
        client.export(a.key,a.numbers,a.out)
    elif a.action=="context":
        print(json.dumps(client.call("get_context",key=a.key,number=a.number),ensure_ascii=False))
    else:
        for tool in ["search_knowledge","search_images"]:
            print(json.dumps(client.call(tool,query=a.query),ensure_ascii=False))
