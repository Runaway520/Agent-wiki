"""Initialize or use one user-scoped Wiki profile. No command-line secrets."""
import argparse
import json
import re
import ssl
import sys
from wiki_profile import PROFILE, TEMPLATE, Problem, load, persist, save, validate
from wiki_transport import Client


def configure(a):
    if a.ssh_key and not a.ssh_user:
        raise Problem("使用 SSH 密钥需要指定获准的 SSH 用户。")
    if PROFILE.exists() and not a.replace:
        raise Problem("已有用户配置。日常使用 check 或 search，明确更换连接才使用 --replace。")
    c = load(TEMPLATE)
    c.update(server_ip=a.server, project_id=a.project_id.lower(), project_name=a.project_name,
             connection_mode=a.mode, test_query=a.query)
    ssh = c["ssh"]
    if a.ssh_user and a.mode not in ("auto", "ssh"):
        raise Problem("只有 ssh 或 auto 可指定 SSH 用户。")
    if a.ssh_user and a.mcp_host:
        raise Problem("只选择一种授权入口。")
    ssh.update(enabled=bool(a.ssh_user), use_key=a.ssh_key, username=a.ssh_user, remote_host=a.loopback, port=a.ssh_port)
    if a.mode == "mcp" or a.mcp_host:
        if a.mode not in ("mcp", "auto"):
            raise Problem("仅 mcp 或 auto 可设置网关。")
        c["agent_wiki"].update(host=a.mcp_host or a.server, path=a.mcp_path)
        section = "agent_wiki"
    else:
        section = "llm_wiki"
    if a.port is not None:
        c[section]["port"] = a.port
    c["connection_mode"] = validate(c)
    if c["connection_mode"] == "mcp" and c["project_id"]:
        raise Problem("读者 MCP 按网关授权范围查询，无法校验原版 UUID。请确认范围，勿指定 --project-id。")
    return c


def run(a):
    init = a.action == "init"
    c = configure(a) if init else load()
    if not init and c.get("initialized") is not True:
        raise Problem("连接尚未通过初始化验证。")
    mode = validate(c)
    cli = Client(c, mode, init and a.prompt, c["ssh"].get("use_key", False))
    try:
        cli.connect()
        result = {"ok":True, "mode":mode, "version":cli.version}
        if mode == "mcp":
            result["scope"] = "MCP 已发布范围，未核实项目 UUID"
        else:
            result.update(project=c["project_name"], project_id=c["project_id"])
        if a.action == "read":
            if mode == "mcp":
                if not a.key or a.number is None:
                    raise Problem("MCP 读取需要 --key 和 --number。")
                result["context"] = cli.context(a.key, a.number)
            else:
                result.update(path=a.path, content=cli.read(a.path))
        else:
            query = getattr(a, "query", None) or c.get("test_query")
            if not query or not query.strip():
                raise Problem("请指定测试词或检索词。")
            method, hits = cli.search(query)
            result.update(search_mode=method, returned=len(hits))
            if a.action == "search":
                result["hits"] = hits
            else:
                if not hits:
                    raise Problem("已连接但测试词未命中，请换用已知可查的主题。")
                first = hits[0]
                if mode == "mcp":
                    block = first.get("block", first)
                    key = first.get("key") or block.get("key")
                    number = block.get("number", first.get("number"))
                    if not key or number is None:
                        raise Problem("MCP 搜索结果缺少版本键或块号，不能确认上下文。")
                    cli.context(key, number)
                    result["source"] = block.get("source",first.get("source"))
                    result["context_verified"] = True
                else:
                    page = cli.read(first["path"])
                    result.update(source=first["path"], title=first.get("title"), characters=len(page))
        if init:
            if a.save_credentials:
                persist(c, cli.values)
            c["initialized"] = True
            save(c)
            result["initialized"] = True
        return result, cli.values.copy()
    finally:
        cli.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    add = subs.add_parser("init")
    add.add_argument("--mode", choices=["auto","local","remote","ssh","mcp"], default="auto")
    add.add_argument("--server", required=True)
    add.add_argument("--project-id", default="")
    add.add_argument("--project-name", default="")
    add.add_argument("--port", type=int)
    add.add_argument("--ssh-port", type=int, default=22)
    add.add_argument("--ssh-user", default="")
    add.add_argument("--loopback", default="localhost")
    add.add_argument("--ssh-key", action="store_true")
    add.add_argument("--mcp-host", default="")
    add.add_argument("--mcp-path", default="/mcp")
    add.add_argument("--query", required=True)
    add.add_argument("--prompt", action="store_true")
    add.add_argument("--save-credentials", action="store_true")
    add.add_argument("--replace", action="store_true")
    subs.add_parser("check").add_argument("--query")
    subs.add_parser("search").add_argument("query")
    read = subs.add_parser("read")
    read.add_argument("path", nargs="?", default="")
    read.add_argument("--key")
    read.add_argument("--number", type=int)
    args = parser.parse_args()
    try:
        result, values = run(args)
        output = json.dumps(result, ensure_ascii=False)
        for value in values.values():
            if value:
                output = output.replace(json.dumps(value, ensure_ascii=False)[1:-1], "[hidden]")
        print(re.sub(r"lw_[a-zA-Z0-9_-]{16,}", "[hidden]", output))
        return 0
    except Problem as exc:
        msg = str(exc)
    except ImportError as exc:
        msg = "缺少依赖 " + str(exc.name) + "，请安装 scripts/requirements-client.txt。"
    except PermissionError:
        msg = "访问被拒绝，请在获准的当前用户环境下重试，不要重新初始化。"
    except ssl.SSLCertVerificationError:
        msg = "TLS 证书校验失败，请核对域名、证书和受信任的 CA。"
    except (TimeoutError, ConnectionError, OSError) as exc:
        msg = "网络或本地读写失败，请检查端口、权限和网络。 " + type(exc).__name__
    except Exception as exc:
        msg = "请检查连接配置、系统凭据和接口返回格式。 " + type(exc).__name__
    print(json.dumps({"ok":False, "error":msg},ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
