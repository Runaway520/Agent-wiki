"""Read-only LLM Wiki API and Agent-Wiki reader transports."""
import http.client
import json
from pathlib import Path
from urllib.parse import urlencode
from wiki_profile import Problem, secret


class Client:
    def __init__(self, c, mode, prompt=False, use_key=False):
        self.cfg, self.mode, self.prompt, self.use_key = c, mode, prompt, use_key
        self.ssh = None
        self.values = {}
        self.headers = {}
        self.version = None
        self.seq = 0
        self.host, self.port = c["server_ip"], c["llm_wiki"]["port"]
        self.tls = mode in ("mcp", "remote")
        self.root = "/api/v1/projects/" + c["project_id"]

    def close(self):
        if self.ssh:
            self.ssh.close()
        self.headers.clear()
        self.values.clear()

    def connect(self):
        c = self.cfg
        if self.mode == "mcp":
            self.host, self.port = c["agent_wiki"]["host"], c["agent_wiki"]["port"]
            self.authorize(c["agent_wiki"]["token_env"])
            self.start_mcp()
            return
        if self.mode == "ssh":
            self.start_ssh()
        health = self.request("/api/v1/health")
        if not health.get("ok") or not health.get("authConfigured") or health.get("enabled") is False:
            raise Problem("原版 API 健康检查或授权状态异常。请核对服务和端口。")
        self.authorize(c["llm_wiki"]["token_env"])
        projects = self.request("/api/v1/projects")
        if not any(p.get("id") == c["project_id"] and p.get("name") == c["project_name"]
                   for p in projects.get("projects", [])):
            raise Problem("项目 UUID 或名称不匹配，未切换到其他项目。")
        self.version = health.get("version")

    def authorize(self, role):
        value = secret(self.cfg, role, self.prompt)
        if any(ch.isspace() for ch in value):
            raise Problem("令牌含空白字符。")
        self.values[role] = value
        self.headers["Authorization"] = "Bearer " + value

    def start_ssh(self):
        import paramiko
        ssh = self.cfg["ssh"]
        user, port, role = ssh["username"], ssh["port"], ssh["password_env"]
        self.ssh = paramiko.SSHClient()
        known = Path.home()/".ssh"/"known_hosts"
        if known.is_file():
            self.ssh.load_host_keys(str(known))
        ident = self.host if port == 22 else f"[{self.host}]:{port}"
        if not self.ssh.get_host_keys().lookup(ident):
            raise Problem("未找到受信任的主机密钥。先通过管理员核对指纹并登记到 known_hosts。")
        pw = "" if self.use_key else secret(self.cfg, role, self.prompt, optional=True)
        try:
            self.ssh.connect(self.host, port=port, username=user, password=pw or None,
                             timeout=10, banner_timeout=10, auth_timeout=15,
                             look_for_keys=not pw, allow_agent=not pw)
        except paramiko.BadHostKeyException:
            raise Problem("SSH 主机指纹不匹配，已停止连接。") from None
        except paramiko.AuthenticationException:
            raise Problem("SSH 身份验证失败。") from None
        except paramiko.SSHException:
            raise Problem("SSH 连接失败，请检查主机密钥、网络和授权。") from None
        self.values[role] = pw
        self.host = ssh["remote_host"]

    def request(self, path, body=None, rpc=False):
        cls = http.client.HTTPSConnection if self.tls else http.client.HTTPConnection
        conn = cls(self.host, self.port, timeout=35)
        headers = {**self.headers, "Connection":"close", "Accept":"application/json"}
        if rpc:
            headers["Accept"] += ", text/event-stream"
        if body is not None:
            headers["Content-Type"] = "application/json"
        try:
            if self.ssh:
                t = self.ssh.get_transport()
                try:
                    conn.sock = t.open_channel("direct-tcpip", (self.host, self.port), ("localhost", 0), timeout=10)
                    conn.sock.settimeout(35)
                except Exception:
                    raise Problem("SSH 已连接，转发失败。检查回环地址、API 端口和转发权限。") from None
            conn.request("GET" if body is None else "POST", path,
                         None if body is None else json.dumps(body).encode(), headers)
            response = conn.getresponse()
            if response.status not in (200, 202, 204):
                raise Problem("HTTP " + str(response.status) + "，请核对入口、授权类型和访问范围。")
            if rpc and body.get("method") == "initialize" and response.getheader("Mcp-Session-Id"):
                self.headers["Mcp-Session-Id"] = response.getheader("Mcp-Session-Id")
            if rpc and "id" not in body:
                return None
            limit = 12 * 1024 * 1024
            if rpc and "text/event-stream" in response.getheader("Content-Type", ""):
                data = []
                while limit > 0:
                    line = response.readline(limit)
                    if not line:
                        break
                    limit -= len(line)
                    if line.startswith(b"data:"):
                        data.append(line[5:].strip())
                    elif not line.strip() and data:
                        obj = json.loads(b"\n".join(data))
                        if obj.get("id") == body["id"]:
                            return obj
                        data.clear()
                raise Problem("MCP 未返回匹配的事件。")
            data = response.read(limit+1)
            if len(data) > limit:
                raise Problem("响应过大，请缩小查询范围。")
            result = json.loads(data)
            if not isinstance(result, dict) or result.get("ok") is False:
                raise Problem("接口没有返回有效数据。")
            if not rpc and self.root + "/" in path and result.get("projectId") != self.cfg["project_id"]:
                raise Problem("返回项目 ID 缺失或不一致。")
            return result
        finally:
            conn.close()

    def rpc(self, method, params):
        self.seq += 1
        body = {"jsonrpc":"2.0", "method":method, "params":params}
        if not method.startswith("notifications/"):
            body["id"] = self.seq
        r = self.request(self.cfg["agent_wiki"]["path"], body, rpc=True)
        if "id" not in body:
            return
        if r.get("id") != self.seq or "error" in r or "result" not in r:
            raise Problem("MCP 调用失败，检查协议和授权。")
        return r["result"]

    def start_mcp(self):
        info = self.rpc("initialize", {"protocolVersion":"2025-03-26", "capabilities":{},
                                       "clientInfo":{"name":"agent-wiki-reader","version":"1.0"}})
        self.version = info["protocolVersion"]
        self.headers["MCP-Protocol-Version"] = self.version
        self.rpc("notifications/initialized", {})
        names = {t["name"] for t in self.rpc("tools/list", {})["tools"]}
        if not {"search_knowledge", "get_context"} <= names:
            raise Problem("当前 MCP 入口没有完整的读者检索工具。")

    def tool(self, name, args):
        r = self.rpc("tools/call", {"name":name, "arguments":args})
        if r.get("isError"):
            raise Problem("MCP 检索或读取失败，请核对发布版本和权限。")
        return json.loads(r["content"][0]["text"])

    def search(self, query):
        if self.mode == "mcp":
            data = self.tool("search_knowledge", {"query":query, "offset":0})
            return "mcp", data["hits"]
        data = self.request(self.root+"/search", {"query":query, "topK":5, "includeContent":False})
        return data.get("mode"), data["results"]

    def read(self, path):
        if not path.startswith("wiki/") or ".." in path.split("/") or "\\" in path or not path.endswith(".md"):
            raise Problem("只允许读取项目 wiki/ 内的 Markdown。")
        r = self.request(self.root+"/files/content?"+urlencode({"path":path}))
        if r.get("path", path) != path or not r.get("content", "").strip():
            raise Problem("原文路径不一致或正文为空。")
        return r["content"]

    def context(self, key, number):
        r = self.tool("get_context", {"key":key, "number":int(number), "radius":2})
        if not r or not has_text(r):
            raise Problem("MCP 返回的上下文没有可核对的正文。")
        return r


def has_text(obj):
    if isinstance(obj, dict):
        return any((k in ("text", "content", "markdown", "body") and isinstance(v, str) and v.strip())
                   or has_text(v) for k,v in obj.items())
    return isinstance(obj, list) and any(map(has_text, obj))
