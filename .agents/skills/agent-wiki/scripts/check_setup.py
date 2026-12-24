"""Local, read-only preflight. Never print endpoints or credentials."""
import argparse
import ipaddress
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

def local_host(name):
    if name == "localhost":
        return True
    try:
        return ipaddress.ip_address(name).is_loopback
    except ValueError:
        return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path)
    args = parser.parse_args()
    try:
        u = urlsplit(os.getenv("AGENT_WIKI_URL", ""))
        valid = bool(u.hostname and not (u.username or u.password or u.query or u.fragment)
                     and (u.scheme == "https" or (u.scheme == "http" and local_host(u.hostname)))
                     and u.path.rstrip("/").endswith("/mcp") and u.port != 0)
    except ValueError:
        valid = False
    result = {"reader_cli_url_valid":valid, "reader_token_present":bool(os.getenv("AGENT_WIKI_TOKEN","").strip()), "network_tested":False}
    try:
        import sys
        import importlib.util
        from wiki_profile import PROFILE, load, validate
        result["profile_present"] = PROFILE.is_file()
        result["initialized"] = False
        required = ["yaml"]
        if PROFILE.is_file():
            c = load()
            mode = validate(c)
            result["mode"] = mode
            result["initialized"] = c.get("initialized") is True
            if mode == "ssh":
                required.append("paramiko")
            if sys.platform == "win32":
                required.append("win32cred")
        result["missing_modules"] = [name for name in required if not importlib.util.find_spec(name)]
    except PermissionError:
        result["profile_error"] = "access_denied"
    except ModuleNotFoundError as error:
        result["missing_modules"] = [error.name]
    except Exception:
        result["profile_error"] = "invalid or inaccessible profile"
    if args.repo:
        result["missing_files"] = [n for n in ("AGENTS.md","SECURITY.md","deploy.py","reader.py","suite.py","wiki_pages.py","docs/suite.md") if not (args.repo/n).is_file()]
    print(json.dumps(result))

if __name__ == "__main__":
    main()
