"""User-scoped settings and optional Windows Credential Manager storage."""
import getpass
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import uuid

import yaml

BASE = Path(__file__).resolve().parents[1]
PROFILE = Path(os.environ.get("CODEX_HOME") or Path.home()/".codex") / "agent-wiki" / "connection.yaml"
TEMPLATE = BASE / "assets" / "connection.example.yaml"


class Problem(Exception):
    pass


def load(path=PROFILE):
    if not path.is_file():
        raise Problem("尚未初始化，请先运行 init。")
    try:
        cfg = yaml.safe_load(path.read_text(encoding="utf-8-sig"))["knowledge_base"]
    except (yaml.YAMLError, KeyError, TypeError, UnicodeError):
        raise Problem("配置格式无效，保留原文件并检查 YAML。") from None
    return cfg


def check_host(s):
    if not s or s != s.strip():
        raise Problem("请在初始化时提供服务器 IP 或域名。")
    try:
        ipaddress.ip_address(s)
    except ValueError:
        if len(s) > 253 or not all(re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", x) for x in s.split(".")):
            raise Problem("主机字段只填 IP 或域名，协议、端口和路径分开填。")


def loopback(s):
    try:
        return ipaddress.ip_address(s).is_loopback
    except ValueError:
        return s.lower() == "localhost"


def validate(c):
    mode = c["connection_mode"]
    server = c["server_ip"]
    ssh, api, mcp = c["ssh"], c["llm_wiki"], c["agent_wiki"]
    check_host(server)
    if mode == "auto":
        if mcp["host"]:
            mode = "mcp"
        elif loopback(server):
            mode = "local"
        elif ssh["enabled"] is True:
            mode = "ssh"
        else:
            mode = "remote"
    if mode not in ("mcp", "ssh", "local", "remote"):
        raise Problem("未知连接模式。")
    if mode == "local" and not loopback(server):
        raise Problem("local 仅用于本机回环地址。")
    if mode == "ssh" and (ssh["enabled"] is not True or not ssh["username"].strip() or not loopback(ssh["remote_host"])):
        raise Problem("SSH 需明确授权、指定用户并使用服务器回环地址。")
    for entry in (ssh, api, mcp):
        if type(entry["port"]) is not int or not 1 <= entry["port"] <= 65535:
            raise Problem("端口必须在 1 到 65535 之间。")
    if mode == "mcp":
        check_host(mcp["host"])
        if not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)*/mcp", mcp["path"]):
            raise Problem("请确认网关路径以 /mcp 结尾。")
    else:
        try:
            if str(uuid.UUID(c["project_id"])) != c["project_id"] or not c["project_name"].strip():
                raise ValueError()
        except (ValueError, AttributeError):
            raise Problem("原版 API 需要项目名称和 UUID。") from None
    if (api["token_env"], mcp["token_env"], ssh["password_env"]) != (
            "LLM_WIKI_API_TOKEN", "AGENT_WIKI_TOKEN", "AGENT_WIKI_SSH_PASSWORD"):
        raise Problem("凭据变量名称与当前模板不符。")
    return mode


def save(c):
    PROFILE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=PROFILE.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            yaml.safe_dump({"knowledge_base": c}, out, allow_unicode=True, sort_keys=False)
        os.replace(tmp, PROFILE)
    finally:
        Path(tmp).unlink(missing_ok=True)


def target(c, role):
    data = {k:v for k,v in c.items() if k not in ("initialized", "test_query")}
    scope = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:32]
    return "AgentWiki/" + scope + "/" + role


def stored(c, role):
    if sys.platform != "win32":
        return ""
    try:
        import pywintypes, win32cred as wc
    except ImportError:
        return ""
    try:
        return wc.CredRead(target(c, role), wc.CRED_TYPE_GENERIC)["CredentialBlob"].decode("utf-16-le")
    except pywintypes.error as exc:
        if exc.winerror == 1168:
            return ""
        raise Problem("当前用户无法访问系统凭据，请检查登录会话。") from None


def persist(c, values):
    if sys.platform != "win32":
        raise Problem("此平台请使用系统安全注入的环境变量。")
    import win32cred as wc
    for role, value in values.items():
        if value:
            wc.CredWrite(dict(Type=wc.CRED_TYPE_GENERIC, TargetName=target(c, role),
                              CredentialBlob=value, UserName=role,
                              Persist=wc.CRED_PERSIST_LOCAL_MACHINE), 0)
            if stored(c, role) != value:
                raise Problem("系统凭据写入复核失败。")


def secret(c, role, prompt=False, optional=False):
    if prompt:
        if not sys.stdin.isatty():
            raise Problem("请在本机交互终端使用隐藏输入。")
        print("输入 " + role + "（隐藏输入）", flush=True)
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            value = getpass.getpass("")
    else:
        value = os.getenv(role) or stored(c, role)
    if not value and not optional:
        raise Problem("缺少凭据 " + role + "，请使用系统凭据或安全环境注入。")
    return value
