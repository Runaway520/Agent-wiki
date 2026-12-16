"""Read a particular LLM Wiki project and exchange original bytes via ImmichMCP."""
import base64
import json
import os
import re
import uuid
from urllib import request, parse
from contextlib import contextmanager

MAX = 16 * 1024 * 1024


def env(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise ValueError("Missing " + name)
    return value


def endpoint(name):
    url = env(name).rstrip("/")
    p = parse.urlsplit(url)
    if not p.hostname or p.username is not None or p.query or p.fragment:
        raise ValueError("Unexpected endpoint: " + name)
    if p.scheme != "https" and not (p.scheme == "http" and
                                     p.hostname in {"127.0.0.1", "::1", "localhost"}):
        raise ValueError("Use HTTPS or an SSH tunnel to loopback: " + name)
    return url


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Refusing redirect")


net = request.build_opener(request.ProxyHandler({}), NoRedirect())


def limited(r, limit=2 * MAX):
    data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Response too large")
    return data


def wire(url, headers, body=None, method=None):
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
    return net.open(request.Request(url, data, headers, method=method), timeout=75)


def receive(r, seq):
    if r.headers.get_content_type() != "text/event-stream":
        return json.loads(limited(r))
    parts = []
    remaining = 2 * MAX
    while True:
        line = r.readline(remaining + 1)
        if not line or len(line) > remaining:
            raise ValueError("Incomplete or oversized SSE")
        remaining -= len(line)
        if line.startswith(b"data:"):
            parts.append(line[5:].strip())
        if not line.strip() and parts:
            obj = json.loads(b"\n".join(parts))
            if obj.get("id") == seq:
                return obj
            parts = []


class MCP:
    def __init__(self, upload=False):
        self.url = endpoint("IMMICH_MCP_URL")
        self.headers = {"Content-Type": "application/json",
                        "Accept": "application/json, text/event-stream"}
        token = os.getenv("IMAGE_WIKI_TOKEN")
        if token:
            self.headers["Authorization"] = "Bearer " + token
        elif parse.urlsplit(self.url).hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("Missing IMAGE_WIKI_TOKEN")
        self.seq = 0
        self.tool = "immich_assets_" + ("upload" if upload else "download_original")

    def rpc(self, method, params, notification=False):
        self.seq += 1
        msg = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notification:
            msg["id"] = self.seq
        with wire(self.url, self.headers, msg) as r:
            if r.headers.get("Mcp-Session-Id"):
                self.headers["Mcp-Session-Id"] = r.headers["Mcp-Session-Id"]
            if notification:
                return
            obj = receive(r, self.seq)
        if obj.get("id") != self.seq or "result" not in obj:
            raise ValueError("MCP request failed: " + method)
        return obj["result"]

    def call(self, name, **args):
        result = self.rpc("tools/call", {"name": name, "arguments": args})
        if result.get("isError"):
            raise ValueError("MCP tool failed: " + name)
        for item in result.get("content", []):
            if item.get("type") == "image":
                return base64.b64decode(item["data"], validate=True)
            if item.get("type") == "resource" and "blob" in item["resource"]:
                return base64.b64decode(item["resource"]["blob"], validate=True)
        result_data = result.get("structuredContent")
        if result_data is None:
            raw = next((x["text"] for x in result.get("content", []) if x["type"] == "text"), "{}")
            try:
                result_data = json.loads(raw)
            except ValueError:
                result_data = {}
        if not isinstance(result_data, dict) or result_data.get("ok") is False:
            raise ValueError("Unexpected MCP response")
        return result_data.get("result", result_data)

    def upload(self, data, filename):
        result = self.call("immich_assets_upload", fileName=filename,
                           fileContent=base64.b64encode(data).decode("ascii"))
        return str(uuid.UUID(result.get("asset_id") or result.get("assetId") or result["id"]))

    def download(self, asset):
        asset = str(uuid.UUID(asset))
        result = self.call("immich_assets_download_original", id=asset)
        if isinstance(result, bytes):
            return result
        link = result.get("original_url") or result.get("originalUrl") or result.get("url")
        path = "/api/assets/" + asset + "/original"
        if not link or parse.urlsplit(link).path != path:
            raise ValueError("Expected original image or a matching Immich original path")
        # Never forward credentials to a host or URL supplied by the model/server.
        with wire(endpoint("IMMICH_URL") + path, {"x-api-key": env("IMMICH_API_KEY")}) as r:
            return limited(r, MAX)


@contextmanager
def session(upload=False):
    m = MCP(upload)
    try:
        init = m.rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                    "clientInfo": {"name": "docx-wiki-immich", "version": "0.1.0"}})
        m.headers["MCP-Protocol-Version"] = init["protocolVersion"]
        m.rpc("notifications/initialized", {}, True)
        if os.getenv("MCP_MODE", "static") == "gateway":
            m.call("immich_tools_enable", tools=[m.tool])
        yield m
    finally:
        if "Mcp-Session-Id" in m.headers:
            try:
                wire(m.url, m.headers, method="DELETE").close()
            except (OSError, ValueError):
                pass


class Wiki:
    def __init__(self):
        self.base = endpoint("LLM_WIKI_URL") + "/api/v1"
        self.headers = {"Content-Type": "application/json"}
        health = self.get("/health")
        if not health.get("authConfigured") or health.get("allowUnauthenticated"):
            raise ValueError("Enable authenticated Wiki API first")
        self.headers["Authorization"] = "Bearer " + env("LLM_WIKI_API_TOKEN")
        project = env("LLM_WIKI_PROJECT")
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", project) or project == "current":
            raise ValueError("Use a fixed project ID")
        if not any(p["id"] == project for p in self.get("/projects")["projects"]):
            raise ValueError("Project not found")
        self.root = "/projects/" + project

    def get(self, path, data=None):
        with wire(self.base + path, self.headers, data) as r:
            return json.loads(limited(r))

    def search(self, text):
        return [r["path"] for r in self.get(self.root + "/search",
                {"query": text, "topK": 10})["results"]]

    def source_keys(self):
        tree = self.get(self.root + "/files?root=sources&recursive=true&maxFiles=10000")
        def walk(node):
            if isinstance(node, list):
                for child in node:
                    yield from walk(child)
            elif isinstance(node, dict):
                path = node.get("path")
                if isinstance(path, str) and not node.get("isDir"):
                    match = re.fullmatch(r"raw/sources/(dwi-[0-9a-f]{64})\.md", path)
                    if match:
                        yield match[1]
                for name in ("files", "children", "tree"):
                    yield from walk(node.get(name))
        return sorted(set(walk(tree)))

    def read(self, path):
        if not re.fullmatch(r"raw/sources/dwi-[0-9a-f]{64}\.md", path):
            raise ValueError("Expected raw/sources/dwi-<64 hex>.md")
        return self.get(self.root + "/files/content?path=" + parse.quote(path))["content"]

    def rescan(self):
        with wire(self.base + self.root + "/sources/rescan", self.headers, method="POST") as r:
            if json.loads(limited(r)).get("ok") is not True:
                raise ValueError("Rescan failed")
